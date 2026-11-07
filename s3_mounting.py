#Python script to mount RClone
#At the moment, configurations/commands are not yet setup to be modular

import subprocess
from pathlib import Path
import os
import string, sys
from dotenv import load_dotenv

load_dotenv()

rclone = Path(os.getenv("RCLONE_BINARY_LOCATION"))
s3_config_path = Path(os.getenv("S3_CONFIG_LOCATION"))


def main(rclone_config_file, drive_name, letter):

    #Variables that is allowed to be modular/interchangable
    command = 'mount' #Command to mount for rclone, currently set to mount for this file
    mount_name = f"{drive_name}:" #Setting drive name based on configurations passed onto the arguement
    drive = f"{letter}:" #Setting Windows drive letter based on configs passed 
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
        rclone_config_file])
    