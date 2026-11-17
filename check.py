#A dedicated file that runs checks and unittests to ensure that the application is working as intended

#==========Imports==========
import unittest
import subprocess
from runtime import rclone_binary
#===========================

#Test cases for RClone and Drives
class CheckCases(unittest.TestCase):
    def test_rclone_exists(self):
        try:
            result = subprocess.run([
                rclone_binary(), "version",
            ], capture_output=True, text=True, timeout=15,
                stdin=subprocess.DEVNULL)
        except (OSError, subprocess.TimeoutExpired) as error:
            self.fail(f"Cannot run rclone: {error}")

        self.assertEqual(
            result.returncode,
            0,
            msg=f"Rclone failed to run: {result.stderr}",
        )


if __name__ == "__main__":
    unittest.main()