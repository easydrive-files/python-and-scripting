#==========Imports==========
import base64
import ctypes
import http.client
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from dotenv import load_dotenv
#===========================

REMOTE_CHECK_TIMEOUT_SECONDS = 15


def _logical_drive_mask():
    if os.name != "nt":
        raise OSError("Drive-letter mounting requires Windows.")
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    get_drives = kernel32.GetLogicalDrives
    get_drives.argtypes = []
    get_drives.restype = ctypes.c_uint32
    mask = get_drives()
    if not mask:
        raise ctypes.WinError(ctypes.get_last_error())
    return mask


def check_drive_letter_available(letter):
    if not isinstance(letter, str) or len(letter) != 1 or letter not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        raise ValueError("Select a drive letter from A to Z.")
    try:
        # Inspect assigned letters without opening a potentially offline drive.
        mask = _logical_drive_mask()
    except OSError as error:
        raise RuntimeError(
            "Could not verify drive-letter availability. No drive was mounted."
        ) from error
    if mask & (1 << (ord(letter) - ord("A"))):
        raise RuntimeError(
            f"Drive {letter}: is already in use. Please pick a different drive letter. "
            "No drive was mounted."
        )


def check_remote_access(rclone, config_path, drive_name):
    """Require an authenticated listing before exposing a drive to Windows."""
    print(f"Checking access to remote {drive_name!r} before mounting...", flush=True)
    command = [
        str(rclone), "lsf", f"{drive_name}:",
        "--config", str(config_path),
        "--max-depth", "1",
        "--contimeout", "3s",
        "--timeout", "5s",
        "--retries", "1",
        "--low-level-retries", "1",
        "--log-level", "ERROR",
    ]
    try:
        # An empty listing is valid. Only a successful exit proves access.
        # Discard object names; leave rclone's diagnostic errors in the backend log.
        subprocess.run(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            check=True,
            timeout=REMOTE_CHECK_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as error:
        raise RuntimeError(
            f"Remote access check timed out after {REMOTE_CHECK_TIMEOUT_SECONDS} seconds. "
            "Check the storage server and network connection. No drive was mounted."
        ) from error
    except subprocess.CalledProcessError as error:
        raise RuntimeError(
            "Remote storage is unavailable or access was denied "
            f"(rclone exit code {error.returncode}). "
            "Check the server, network, and credentials. No drive was mounted."
        ) from error
    except OSError as error:
        raise RuntimeError(
            "Could not run the remote access check. "
            "Check the rclone executable configuration. No drive was mounted."
        ) from error


def rclone_binary():
    load_dotenv(Path(__file__).resolve().parent / ".env")

    value = os.getenv("RCLONE_BINARY_LOCATION", "").strip()

    return (
        os.path.expandvars(os.path.expanduser(value))
        if value
        else "rclone"
    )


def mount(rclone, config_path, drive_name, letter):
    # rclone mount can create a drive even when its remote is offline. Gate all
    # mount entry points here, before creating a control file or mount process.
    check_remote_access(rclone, config_path, drive_name)
    session = Path(config_path).resolve().parent
    # Use a fresh hierarchy even if a caller reuses a config or drive letter.
    # Retain it after shutdown: an interrupted upload may exist only in cache.
    try:
        cache_dir = Path(tempfile.mkdtemp(prefix="cache-", dir=session))
    except OSError as error:
        raise RuntimeError(
            "Could not create an isolated mount cache. "
            "Check free disk space and session directory permissions. No drive was mounted."
        ) from error
    print(f"Remote access verified. Starting drive {letter}:...", flush=True)
    print(f"Mount cache (retained for recovery): {cache_dir}", flush=True)

    #Select a local port for this mount's control connection.
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]

    user = "easydrive"
    password = secrets.token_urlsafe(32)

    env = os.environ.copy()
    env.update(
        RCLONE_RC_USER=user,
        RCLONE_RC_PASS=password,
        RCLONE_RC_NO_AUTH="false",
    )

    command = [
        str(rclone),
        "mount",
        f"{drive_name}:",
        f"{letter}:",
        "--vfs-cache-mode", "writes",
        "--cache-dir", str(cache_dir),
        "-v",
        "--config", str(config_path),
        "--rc",
        "--rc-addr", f"127.0.0.1:{port}",
    ]

    control_file = session / "mount-control.json"

    # Remote checks and authorization may take time after the UI selection.
    # Recheck at the last moment, before rclone can create a Windows drive.
    check_drive_letter_available(letter)
    process = subprocess.Popen(
        command,
        env=env,
        stdin=subprocess.DEVNULL,
    )

    try:
        fd, temporary = tempfile.mkstemp(
            dir=control_file.parent,
            suffix=".tmp",
        )

        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(
                    {
                        "port": port,
                        "user": user,
                        "password": password,
                        "pid": process.pid,
                        "cache_dir": str(cache_dir),
                    },
                    handle,
                )

            os.replace(temporary, control_file)

        finally:
            Path(temporary).unlink(missing_ok=True)

    except Exception:
        process.terminate()
        process.wait()
        raise

    code = process.wait()

    if code:
        raise subprocess.CalledProcessError(code, command)


def rc_call(control, method):
    credentials = (
        f"{control['user']}:{control['password']}"
    ).encode("utf-8")

    token = base64.b64encode(credentials).decode("ascii")

    request = urllib.request.Request(
        f"http://127.0.0.1:{control['port']}/{method}",
        data=b"{}",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Basic {token}",
        },
        method="POST",
    )

    #Keep local requests out of any configured HTTP proxy.
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({})
    )

    try:
        with opener.open(request, timeout=5) as response:
            return json.load(response)

    except urllib.error.HTTPError as error:
        raise RuntimeError(
            f"Rclone rejected {method} (HTTP {error.code})."
        ) from error


def request_unmount(control_file):
    with open(control_file, encoding="utf-8") as handle:
        control = json.load(handle)

    if (
        type(control.get("port")) is not int
        or not 1 <= control["port"] <= 65535
    ):
        raise ValueError("Invalid mount control port.")

    actual_pid = rc_call(control, "core/pid").get("pid")

    if actual_pid != control.get("pid"):
        raise RuntimeError(
            "The control endpoint does not match this mount's process."
        )

    stats = rc_call(control, "vfs/stats")
    cache = stats.get("diskCache", {})

    keys = (
        "uploadsInProgress",
        "uploadsQueued",
        "erroredFiles",
    )

    if any(
        type(cache.get(key)) is not int or cache[key] < 0
        for key in keys
    ):
        raise RuntimeError(
            "Cannot verify pending uploads; "
            "the drive was left mounted."
        )

    if any(cache[key] for key in keys):
        raise RuntimeError(
            "Uploads are pending or failed. "
            "Close files, wait for uploads to finish, then retry. "
            "The drive was left mounted."
        )

    try:
        rc_call(control, "core/quit")

    except (
        http.client.RemoteDisconnected,
        ConnectionResetError,
    ):
        # Java still checks that the backend exits and the drive disappears.
        pass

    print(
        "Shutdown requested. Waiting for the drive to disappear.",
        flush=True,
    )


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "unmount":
            raise ValueError(
                "Usage: python runtime.py unmount "
                "<mount-control.json>"
            )

        request_unmount(sys.argv[2])

    except Exception as error:
        print(
            f"Unmount failed: {error}",
            file=sys.stderr,
            flush=True,
        )
        sys.exit(1)
