import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

import google_drive_mounting
import runtime
import s3_mounting


class MountPreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.config = Path(self.temp.name) / "mount-config.conf"
        self.config.write_text("[example]\ntype = s3\n", encoding="utf-8")
        self.output = contextlib.redirect_stdout(io.StringIO())
        self.output.__enter__()
        self.addCleanup(self.output.__exit__, None, None, None)

    def assert_blocked(self, error, expected):
        with patch.object(runtime.subprocess, "run", side_effect=error), \
                patch.object(runtime.subprocess, "Popen") as start_mount, \
                patch.object(runtime.socket, "socket") as socket:
            with self.assertRaisesRegex(RuntimeError, expected):
                runtime.mount("rclone", self.config, "example", "Z")
            start_mount.assert_not_called()
            socket.assert_not_called()
        self.assertFalse((self.config.parent / "mount-control.json").exists())

    def test_unreachable_or_unauthorized_remote_never_starts_mount(self):
        for exit_code in (1, 5):
            with self.subTest(exit_code=exit_code):
                self.assert_blocked(
                    subprocess.CalledProcessError(exit_code, ["rclone", "lsf"]),
                    "unavailable or access was denied.*No drive was mounted",
                )

    def test_hung_remote_never_starts_mount(self):
        self.assert_blocked(
            subprocess.TimeoutExpired(["rclone", "lsf"], 15),
            "timed out after 15 seconds.*No drive was mounted",
        )

    def test_missing_rclone_never_starts_mount(self):
        self.assert_blocked(FileNotFoundError("rclone"), "Could not run.*No drive was mounted")

    def test_empty_accessible_remote_is_checked_before_mount(self):
        calls = []

        def probe(command, **options):
            calls.append("probe")
            self.assertEqual(command[:3], ["rclone", "lsf", "example:"])
            self.assertEqual(command[command.index("--config") + 1], str(self.config))
            for flag, value in (("--max-depth", "1"), ("--contimeout", "3s"),
                                ("--timeout", "5s"), ("--retries", "1"),
                                ("--low-level-retries", "1")):
                self.assertEqual(command[command.index(flag) + 1], value)
            self.assertTrue(options["check"])
            self.assertEqual(options["timeout"], 15)
            self.assertEqual(options["stdin"], subprocess.DEVNULL)
            self.assertEqual(options["stdout"], subprocess.DEVNULL)
            return subprocess.CompletedProcess(command, 0)

        def start(command, **options):
            calls.append("mount")
            self.assertEqual(command[:4], ["rclone", "mount", "example:", "Z:"])
            return Mock(pid=123, wait=Mock(return_value=0))

        with patch.object(runtime.subprocess, "run", side_effect=probe), \
                patch.object(runtime.subprocess, "Popen", side_effect=start), \
                patch.object(runtime, "check_drive_letter_available"), \
                patch.object(runtime.socket, "socket") as socket:
            socket.return_value.__enter__.return_value.getsockname.return_value = ("127.0.0.1", 12345)
            runtime.mount("rclone", self.config, "example", "Z")
        self.assertEqual(calls, ["probe", "mount"])
        control = json.loads((self.config.parent / "mount-control.json").read_text())
        self.assertEqual(control["pid"], 123)

    def test_s3_entry_point_cannot_bypass_check(self):
        with patch.object(s3_mounting, "rclone_binary", return_value="rclone"):
            with patch.object(runtime.subprocess, "run", side_effect=subprocess.CalledProcessError(1, [])), \
                    patch.object(runtime.subprocess, "Popen") as start:
                with self.assertRaises(RuntimeError):
                    s3_mounting.main(self.config, "example", "Z")
                start.assert_not_called()

    def test_google_authorizes_before_checking_access(self):
        events = []

        def offline_probe(*args):
            events.append("probe")
            raise RuntimeError("offline")

        with patch.object(google_drive_mounting, "rclone_binary", return_value="rclone"), \
                patch.object(google_drive_mounting, "get_rclone_config", return_value={"example": {}}), \
                patch.object(google_drive_mounting, "reconnect_drive", side_effect=lambda *args: events.append("authorize")), \
                patch.object(runtime, "check_remote_access", side_effect=offline_probe), \
                patch.object(runtime.subprocess, "Popen") as start:
            with self.assertRaisesRegex(RuntimeError, "offline"):
                google_drive_mounting.main(self.config, "example", "Z")
            start.assert_not_called()
        self.assertEqual(events, ["authorize", "probe"])

    def test_real_probe_process_fails_or_is_killed_before_any_mount(self):
        # Exercise subprocess.run's real failure/timeout handling without
        # creating a Windows drive or depending on an installed rclone/server.
        fixture = self.config.parent / "probe.py"
        fixture.write_text(
            "import sys, time\n"
            "if sys.argv[1] == 'hang': time.sleep(30)\n"
            "sys.exit(5)\n",
            encoding="utf-8",
        )
        real_run = subprocess.run
        real_popen = subprocess.Popen
        for mode in ("fail", "hang"):
            with self.subTest(mode=mode):
                processes = []

                def start(command, **options):
                    self.assertEqual(command[:2], [sys.executable, str(fixture)])
                    process = real_popen(command, **options)
                    processes.append(process)
                    return process

                def probe(command, **options):
                    self.assertEqual(command[1], "lsf")
                    return real_run([sys.executable, str(fixture), mode], **options)

                with patch.object(runtime, "REMOTE_CHECK_TIMEOUT_SECONDS", 0.25), \
                        patch.object(runtime.subprocess, "run", side_effect=probe), \
                        patch.object(runtime.subprocess, "Popen", side_effect=start), \
                        patch.object(runtime.socket, "socket") as socket:
                    with self.assertRaisesRegex(RuntimeError, "No drive was mounted"):
                        runtime.mount("rclone", self.config, "example", "Z")
                    socket.assert_not_called()
                self.assertEqual(len(processes), 1)
                self.assertIsNotNone(processes[0].poll(), "Probe was left running")
                self.assertFalse((self.config.parent / "mount-control.json").exists())


if __name__ == "__main__":
    unittest.main()
