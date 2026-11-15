#==========Imports==========
import base64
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


def rclone_binary():
    load_dotenv(Path(__file__).resolve().parent / ".env")

    value = os.getenv("RCLONE_BINARY_LOCATION", "").strip()

    return (
        os.path.expandvars(os.path.expanduser(value))
        if value
        else "rclone"
    )


def mount(rclone, config_path, drive_name, letter):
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
        "-v",
        "--config", str(config_path),
        "--rc",
        "--rc-addr", f"127.0.0.1:{port}",
    ]

    control_file = (
        Path(config_path).resolve().parent / "mount-control.json"
    )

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