import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import runtime


class DriveLetterTests(unittest.TestCase):
    def test_assigned_letters_are_rejected(self):
        # Includes removable/network mappings even if their roots are unreadable.
        for letter in "ACZ":
            with self.subTest(letter=letter), \
                    patch.object(runtime, "_logical_drive_mask", return_value=1 << (ord(letter) - ord("A"))):
                with self.assertRaisesRegex(RuntimeError, "already in use.*pick a different drive letter"):
                    runtime.check_drive_letter_available(letter)

    def test_unused_letter_is_allowed(self):
        with patch.object(runtime, "_logical_drive_mask", return_value=1 << 2):
            runtime.check_drive_letter_available("Z")

    def test_enumeration_failure_blocks_mount(self):
        with patch.object(runtime, "_logical_drive_mask", side_effect=OSError("cannot enumerate")):
            with self.assertRaisesRegex(RuntimeError, "Could not verify.*No drive was mounted"):
                runtime.check_drive_letter_available("Z")

    def test_invalid_letter_is_rejected_without_enumeration(self):
        with patch.object(runtime, "_logical_drive_mask") as enumerate_drives:
            for letter in ("", "ZZ", "Z:", "z", None):
                with self.subTest(letter=letter), self.assertRaises(ValueError):
                    runtime.check_drive_letter_available(letter)
            enumerate_drives.assert_not_called()

    def test_letter_taken_during_preparation_blocks_rclone(self):
        self.exercise_mount(taken=True)

    def test_free_letter_is_rechecked_immediately_before_rclone(self):
        self.exercise_mount(taken=False)

    def exercise_mount(self, taken):
        with tempfile.TemporaryDirectory() as temp:
            config = Path(temp) / "mount-config.conf"
            config.write_text("[example]\ntype=s3\n", encoding="utf-8")
            events = []
            mask = 1 << 2  # C: occupied; the user selected Z: while it was free.

            def assigned_drives():
                events.append("check letter")
                return mask

            def remote_check(*args):
                nonlocal mask
                events.append("check remote")
                if taken:
                    mask |= 1 << 25

            def launch(*args, **kwargs):
                events.append("launch mount")
                return Mock(pid=123, wait=Mock(return_value=0))

            with contextlib.redirect_stdout(io.StringIO()), \
                    patch.object(runtime, "_logical_drive_mask", side_effect=assigned_drives), \
                    patch.object(runtime, "check_remote_access", side_effect=remote_check), \
                    patch.object(runtime.socket, "socket") as socket, \
                    patch.object(runtime.subprocess, "Popen", side_effect=launch) as start:
                socket.return_value.__enter__.return_value.getsockname.return_value = ("127.0.0.1", 12345)
                runtime.check_drive_letter_available("Z")
                if taken:
                    with self.assertRaisesRegex(RuntimeError, "Drive Z:.*pick a different drive letter"):
                        runtime.mount("rclone", config, "example", "Z")
                    start.assert_not_called()
                    self.assertFalse((Path(temp) / "mount-control.json").exists())
                    self.assertEqual(events, ["check letter", "check remote", "check letter"])
                else:
                    runtime.mount("rclone", config, "example", "Z")
                    self.assertEqual(events, ["check letter", "check remote", "check letter", "launch mount"])
                    control = json.loads((Path(temp) / "mount-control.json").read_text())
                    self.assertEqual(control["pid"], 123)


if __name__ == "__main__":
    unittest.main()
