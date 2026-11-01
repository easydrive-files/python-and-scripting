#Python script to mount RClone
#At the moment, configurations/commands are not yet setup to be modular

import subprocess
from pathlib import Path
import os
import string, sys
from dotenv import load_dotenv

def get_unused_drive_letters():
    if sys.platform != "win32":
        raise OSError("This script only works on Windows.")
        
    # Get all drive letters that are currently taken/used
    # .strip(":\\") converts 'C:\\' into just 'C'
    used_drives = {drive.strip(":\\") for drive in os.listdrives()}

    # Filter the alphabet to find what is left over
    available_letters = [
        f"{letter}:" 
        for letter in list(string.ascii_uppercase)
        if letter not in used_drives
    ]
    
    return available_letters

load_dotenv()

rclone = Path(os.getenv("RCLONE_BINARY_LOCATION"))
s3_config_path = Path(os.getenv("S3_CONFIG_LOCATION"))

#Variables that is allowed to be modular/interchangable
command = 'mount' #Command to mount for rclone, currently set to mount for this file
mount_name = 'TestMount:' #Name of the mount itself
drive = get_unused_drive_letters()[-1] # Uses get_unused_drive_letters() to choose a drive letter automatically. Currently [-1] is used to choose the lowest alphabetical value available (probably Z or Y) but could be a selection from a list in the future
caching = '--vfs-cache-mode' #Enabling VFS Caching 
permission = 'writes' #Caching files for user to access
logging_level = '-v' #Allowing verbose logging
remote_control = '--rc' #Setting to allow remote access
config = '--config'

#Subprocess commands are ran as lists
#EX: ['Command', 'Parameter', 'etc']
try:
    subprocess.run([rclone], capture_output=True) #Testing if rclone is up
except FileExistsError:
    print("RClone is not installed on your computer, or it is not listed in the correct directory!")

#Look and see the drive mount exists
test = subprocess.run([rclone, 'lsf', mount_name], capture_output=True)

print("Is the drive accessible?:", test.returncode)

#Mounting the drive
subprocess.run([
    rclone, 
    command, 
    mount_name, 
    drive, 
    caching, 
    permission, 
    logging_level, 
    remote_control,
    config,
    s3_config_path])