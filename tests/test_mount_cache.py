import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import runtime


class MountCacheTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.config = self.root / "mount config.conf"
        self.config.write_text("[example]\ntype=s3\n", encoding="utf-8")

    def start_mount(self, config, letter="Z", exit_code=0, launch_error=None):
        commands = []

        def start(command, **options):
            commands.append(command)
            if launch_error:
                raise launch_error
            return Mock(pid=123, wait=Mock(return_value=exit_code))

        with contextlib.redirect_stdout(io.StringIO()), \
                patch.object(runtime, "check_remote_access"), \
                patch.object(runtime, "check_drive_letter_available"), \
                patch.object(runtime.socket, "socket") as socket, \
                patch.object(runtime.subprocess, "Popen", side_effect=start):
            socket.return_value.__enter__.return_value.getsockname.return_value = ("127.0.0.1", 12345)
            runtime.mount("rclone", config, "example", letter)
        return Path(commands[0][commands[0].index("--cache-dir") + 1])

    def test_same_remote_on_two_letters_uses_separate_caches(self):
        # Deliberately reuse the config path: isolation must not depend solely
        # on the Java frontend creating different session directories.
        first = self.start_mount(self.config, "Y")
        pending = first / "pending-upload"
        pending.write_bytes(b"unsynced data")
        second = self.start_mount(self.config, "Z")
        self.assertNotEqual(first, second)
        self.assertTrue(first.is_absolute())
        self.assertEqual(first.parent, self.root.resolve())
        self.assertEqual(second.parent, self.root.resolve())
        self.assertTrue(second.is_dir())
        self.assertEqual(pending.read_bytes(), b"unsynced data")
        self.assertFalse((second / "pending-upload").exists())
        control = json.loads((self.root / "mount-control.json").read_text())
        self.assertEqual(control["cache_dir"], str(second))

    def test_reusing_drive_letter_does_not_reuse_previous_cache(self):
        self.assertNotEqual(self.start_mount(self.config), self.start_mount(self.config))

    def test_different_sessions_use_separate_caches(self):
        session = self.root / "another session"
        session.mkdir()
        config = session / self.config.name
        config.write_text(self.config.read_text(), encoding="utf-8")
        first = self.start_mount(self.config)
        second = self.start_mount(config)
        self.assertNotEqual(first, second)
        self.assertEqual(second.parent, session.resolve())

    def test_cache_creation_failure_prevents_mount(self):
        with contextlib.redirect_stdout(io.StringIO()), \
                patch.object(runtime, "check_remote_access"), \
                patch.object(runtime.tempfile, "mkdtemp", side_effect=PermissionError("denied")), \
                patch.object(runtime.subprocess, "Popen") as start:
            with self.assertRaisesRegex(RuntimeError, "isolated mount cache.*No drive was mounted"):
                runtime.mount("rclone", self.config, "example", "Z")
            start.assert_not_called()

    def test_mount_failure_retains_cache_and_recovery_path(self):
        import subprocess
        with self.assertRaises(subprocess.CalledProcessError):
            self.start_mount(self.config, exit_code=1)
        control = json.loads((self.root / "mount-control.json").read_text())
        self.assertTrue(Path(control["cache_dir"]).is_dir())


if __name__ == "__main__":
    unittest.main()
