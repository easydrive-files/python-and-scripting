#Python script to mount Google Drive
#At the moment, configurations/commands are not yet setup to be modular

import subprocess
from pathlib import Path

rclone = Path(__file__).resolve().parent / "rclone.exe" #Finding RClone based off parent folder

#Variables that is allowed to be modular/interchangable
command = 
mount_name = 
drive = 
caching = 
permission = 
logging_level = 
remote_control = 