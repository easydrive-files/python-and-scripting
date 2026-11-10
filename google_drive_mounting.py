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
def check_Rclone(rclone):
    try:
        check = subprocess.run([rclone], capture_output=True) #Testing if rclone is up
    except FileNotFoundError:
        print("RClone is not installed on your computer, or it is not listed in the correct directory!")


#Reconnecting RClone over
def reconnect_drive(rclone, mount_name, config_command, config_path):
    try:
        subprocess.run([
            rclone, 
            'config', 
            'reconnect', 
            mount_name, 
            config_command, 
            config_path], 
            input=b"y\ny\n") #Using old shared_id method
    except subprocess.CalledProcessError:
        raise CouldNotMount("RClone Could Not Mount This Drive")


def check_drive_state(rclone, mount_name, config_command, config_path):
    #Look and see the drive mount exists
    test = subprocess.run([rclone, 'lsf', mount_name, config_command, config_path], capture_output=True)
    print("Is the drive accessible?:", test.returncode)

    return test.returncode


def main(rclone_config_file, drive_name, letter):

    load_dotenv()
    rclone = Path(os.getenv("RCLONE_BINARY_LOCATION"))

    #Variables that is allowed to be modular/interchangable
    command = 'mount' #Command to mount for rclone, currently set to mount for this file
    mount_name = f"{drive_name}:" #Setting drive name based on configurations passed onto the arguement
    drive = f"{letter}:" #Setting Windows drive letter based on configs passed 
    caching = '--vfs-cache-mode' #Enabling VFS Caching 
    permission = 'writes' #Caching files for user to access
    logging_level = '-v' #Allowing verbose logging
    remote_control = '--rc' #Setting to allow remote access
    config = '--config'

    check_Rclone(rclone) #Check if RClone is installed

    #Mounting the drive
    try:
        drive_state = check_drive_state(rclone, mount_name, config, rclone_config_file) #Checks to see if the drive exists

        if drive_state == 0:
            print("Drive is here")
            pass
        elif drive_state == 1:
            reconnect_drive(rclone, config, rclone_config_file) #Attempt to reconnect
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
            rclone_config_file])
    except CannotFindGoogleDrive as e:
        print(e)
    except CouldNotMount as e:
        print(e)
