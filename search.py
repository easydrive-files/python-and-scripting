#==========Imports==========
import json
import subprocess
from runtime import rclone_binary
#==========================

def get_rclone_config(path):
    result = subprocess.run([
        rclone_binary(),
        "config", "dump",
        "--config", str(path),
    ], capture_output=True, text=True, encoding="utf-8",
        check=True, stdin=subprocess.DEVNULL, timeout=30)

    data = json.loads(result.stdout)

    if not isinstance(data, dict) or len(data) != 1:
        raise ValueError(
            "The mount configuration must contain exactly one remote."
        )

    name, settings = next(iter(data.items()))
    if not name or not isinstance(settings, dict):
        raise ValueError("Invalid remote configuration.")

    return data

def get_remote(path):
    name, settings = next(iter(get_rclone_config(path).items()))
    remote_type = settings.get("type")

    if remote_type not in ("drive", "s3"):
        raise ValueError(f"Unsupported drive type: {remote_type!r}")

    return name, remote_type


def get_mount_name(path):
    return get_remote(path)[0]


def get_remote_type(path):
    return get_remote(path)[1]