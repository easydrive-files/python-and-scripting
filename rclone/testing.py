#Python script to mount RClone
#At the moment, configurations/commands are not yet setup to be modular

import subprocess
from pathlib import Path

#Finding RClone based off parent folder
rclone = Path(__file__).resolve().parent / "rclone.exe"

#Subprocess commands are ran as lists
#EX: ['Command', 'Parameter', 'etc']
subprocess.run([rclone]) #Testing if rclone is up

#Look and see the drive mount exists
subprocess.run([rclone, 'lsf', 'TestMount:'])

#Mounting the drive
subprocess.run([rclone, 'mount', 'TestMount:', 'y:', '--vfs-cache-mode', 'writes', '-v', '--rc'])
