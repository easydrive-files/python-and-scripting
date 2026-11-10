
from pathlib import Path
import os
from dotenv import load_dotenv
import subprocess
import re
import json

load_dotenv()
rclone = Path(os.getenv("RCLONE_BINARY_LOCATION"))

def get_rclone_config(path):
    try:
        # Run rclone config dump to output the entire config as valid JSON
        result = subprocess.run(
            [rclone, "config", "dump", "--config", path], 
            capture_output=True, 
            text=True, 
            check=True
        )

        data = json.loads(result.stdout)

        # Strip any additional configs (there should only be one)
        if data:
            first_key = next(iter(data))
            data = {first_key: data[first_key]}

        # Return the config jump as a JSON format
        return data
        
    except subprocess.CalledProcessError as e:
        print(f"Error executing rclone: {e.stderr}")
        return None
    except FileNotFoundError:
        print("rclone CLI is not installed or not in your PATH.")
        return None


def get_mount_name(path):

    config_data = get_rclone_config(path) #Get the RClone dump converted into JSON data

    mount = list(config_data.keys()) #Grab mount details
    mount_name = " ".join(map(str, mount)) #Grab mount name

    return mount_name


def get_remote_type(path):
    config_data = get_rclone_config(path) #Get the RClone dump converted into JSON data

    mount_name = get_mount_name(path)

    drive = config_data.get(mount_name) #Grab drive details based off mount name

    #If the mount/drive exists and is configured correctly
    #Any data needed to be grabbed and passed around cane be handled here
    if drive: 
        remote_type = drive.get("type") #The type of drive

    return remote_type