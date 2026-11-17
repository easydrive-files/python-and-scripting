#===============Imports=================
from runtime import mount, rclone_binary
#=======================================

def main(rclone_config_file, drive_name, letter):
    mount(
        rclone_binary(),
        rclone_config_file,
        drive_name,
        letter,
    )