#===============Imports====================
import subprocess
from runtime import mount, rclone_binary
from search import get_rclone_config
#==========================================


def reconnect_drive(rclone, config_command, config_path, drive_name):
    print("Google authorization required. Complete sign-in in your browser.", flush=True,)

    subprocess.run([
        str(rclone),
        "config", "reconnect",
        f"{drive_name}:",
        config_command, str(config_path),
    ], input="y\ny\nn\n", text=True, check=True, timeout=240)


def main(rclone_config_file, drive_name, letter):
    rclone = rclone_binary()
    settings = get_rclone_config(rclone_config_file)[drive_name]

    service_account = (
        settings.get("service_account_file")
        or settings.get("service_account_credentials")
    )
    env_auth = str(settings.get("env_auth", "false")).lower() == "true"

    if not settings.get("token") and not service_account and not env_auth:
        reconnect_drive(
            rclone, "--config", rclone_config_file, drive_name
        )

    mount(rclone, rclone_config_file, drive_name, letter)