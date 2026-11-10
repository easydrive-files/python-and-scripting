#A dedicated file that runs checks and unittests to ensure that the application is working as intended

import unittest
import subprocess
from dotenv import load_dotenv
from pathlib import Path
import os

load_dotenv()
rclone = Path(os.getenv("RCLONE_BINARY_LOCATION"))

#Test cases for RClone and Drives
class CheckCases(unittest.TestCase):

    def test_rclone_exists(self):
        try:
            result = subprocess.run(
                [rclone, "version"],
                capture_output=True,
                text=True,
            )
        except FileNotFoundError:
            self.fail(
                "Rclone is not installed, or its executable path is incorrect."
            )

        self.assertEqual(
            result.returncode,
            0,
            msg=f"Rclone failed to run: {result.stderr}",
        )

    def test_current_mount(self):
        pass


if __name__ == '__main__':
    unittest.main()