"""Run EasyDrive checks, read the Java-generated files, and dispatch the mount.

Usage:
    python core.py <mount-config.conf path> <driveLetter.conf path>
"""
#===================================Imports========================================
import os
import sys
import unittest

# Keep these existing project modules alongside core.py (or on PYTHONPATH).
import check
import search
import google_drive_mounting
import s3_mounting
#==================================================================================


def read_input(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        raise ValueError(
            "Usage: python core.py <mount-config.conf path> <driveLetter.conf path>"
        )

    config_path = os.path.abspath(args[0])
    letter_path = os.path.abspath(args[1])
    if not os.path.isfile(config_path):
        raise FileNotFoundError(f"Config file not found: {config_path}")
    if not os.path.isfile(letter_path):
        raise FileNotFoundError(f"Drive-letter config file not found: {letter_path}")
    return config_path, letter_path


def read_letter(file):
    with open(file, "r", encoding="utf-8-sig") as handle:
        letter = handle.read().strip().upper()
    if len(letter) != 1 or letter not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        raise ValueError(f"Expected a single A-Z letter in {file}, got: {letter!r}")
    return letter


def main(argv=None):
    rclone_config, letter_config = read_input(argv)
    letter = read_letter(letter_config)

    print("Running tests before starting the program...", flush=True)
    suite = unittest.TestLoader().loadTestsFromModule(check)
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    if not result.wasSuccessful():
        print(
            f"Tests failed! ({len(result.failures)} failures, "
            f"{len(result.errors)} errors)",
            file=sys.stderr,
            flush=True,
        )
        return 1  # Do not dispatch a mount after failed tests.

    print("All tests passed. Preparing mount...", flush=True)
    drive_name = search.get_mount_name(rclone_config)
    drive_type = search.get_remote_type(rclone_config)
    print(f"Mounting {drive_name!r}, type={drive_type}, letter={letter}:", flush=True)

    if drive_type == "drive":
        google_drive_mounting.main(rclone_config, drive_name, letter)
    elif drive_type == "s3":
        s3_mounting.main(rclone_config, drive_name, letter)
    else:
        raise ValueError(f"Unsupported remote type: {drive_type!r}")

    # Java checks whether the selected drive actually appears. A zero exit code
    # alone is not treated as proof that the drive mounted successfully.
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(f"Mount failed: {error}", file=sys.stderr, flush=True)
        sys.exit(1)
