#Python script to mount RClone
#At the moment, configurations/commands are not yet setup to be modular

import subprocess
from pathlib import Path

rclone = Path(__file__).resolve().parent/"rclone"/"rclone.exe" #Finding RClone based off parent folder
s3_config_path = Path(__file__).resolve().parent/"config"/"s3"/"config.conf" #Finding the custom config file

#Variables that is allowed to be modular/interchangable
command = 'mount' #Command to mount for rclone, currently set to mount for this file
mount_name = 'TestMount:' #Name of the mount itself
drive = 'y:' #Setting a name for the drive, currently y
caching = '--vfs-cache-mode' #Enabling VFS Caching 
permission = 'writes' #Caching files for user to access
logging_level = '-v' #Allowing verbose logging
remote_control = '--rc' #Setting to allow remote access
config = '--config'

#Subprocess commands are ran as lists
#EX: ['Command', 'Parameter', 'etc']
subprocess.run([rclone]) #Testing if rclone is up

#Look and see the drive mount exists
subprocess.run([rclone, 'lsf', mount_name])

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