#Mounting Google Drive with RClone
#At the moment, configurations/commands are not yet setup to be modular
#Currently Unit Testing Google Drive Connection and Mounting Capabilities

import subprocess
from pathlib import Path
import os
import string, sys
from dotenv import load_dotenv


class CannotFindGoogleDrive(Exception):
    """Exception raised when RClone Can't Find Google Drive"""
    pass


class CouldNotMount(Exception):
    """Exception raised if RClone cannot reconnect or mount at all"""
    pass


#Check if Rclone exists
def check_Rclone():
    try:
        check = subprocess.run([rclone], capture_output=True) #Testing if rclone is up
    except FileNotFoundError:
        print("RClone is not installed on your computer, or it is not listed in the correct directory!")


#Reconnecting RClone over
def reconnect_drive():
    try:
        subprocess.run([
            rclone, 
            'config', 
            'reconnect', 
            'Test-Google-Drive:', 
            config, 
            google_drive_config_path], 
            input=b"y\ny\n") #Using old shared_id method
    except subprocess.CalledProcessError:
        raise CouldNotMount("RClone Could Not Mount This Drive")


def check_drive_state():
    #Look and see the drive mount exists
    test = subprocess.run([rclone, 'lsf', mount_name, config, google_drive_config_path], capture_output=True)
    print("Is the drive accessible?:", test.returncode)

    return test.returncode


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
google_drive_config_path = Path(os.getenv("GOOGLE_DRIVE_CONFIG_LOCATION"))

#Variables that is allowed to be modular/interchangable
command = 'mount' #Command to mount for rclone, currently set to mount for this file
mount_name = 'Test-Google-Drive:' #Name of the mount itself
drive = get_unused_drive_letters()[-1] # Uses get_unused_drive_letters() to choose a drive letter automatically. Currently [-1] is used to choose the lowest alphabetical value available (probably Z or Y) but could be a selection from a list in the future
caching = '--vfs-cache-mode' #Enabling VFS Caching 
permission = 'writes' #Caching files for user to access
logging_level = '-v' #Allowing verbose logging
remote_control = '--rc' #Setting to allow remote access
config = '--config'

check_Rclone() #Check if RClone is installed

#Mounting the drive
try:
    drive_state = check_drive_state() #Checks to see if the drive exists

    if drive_state == 0:
        print("Drive is here")
        pass
    elif drive_state == 1:
        reconnect_drive() #Attempt to reconnect
        pass
    else:
        raise CannotFindGoogleDrive("Could not connect to Google Drive")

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
        google_drive_config_path])
except CannotFindGoogleDrive as e:
    print(e)
except CouldNotMount as e:
    print(e)
