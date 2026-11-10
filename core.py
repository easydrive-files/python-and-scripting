#The centralized script that calls and configures the every other script

'''
Core Idea:

Java/UI -> Core:
1. Call upon testing scripts to handle a handful of unittests
2. Upon approval from all tests, proceed with program
3. Look off list of custom configs
4. Pull needed data from configs
5. Pass them into the scripts that mount the drive

'''
#==========Easy Drive Scripts/Imports============
import check
import search
import google_drive_mounting
import s3_mounting
#================================================

#==========Other imports==============
import unittest
import sys
import os
#=====================================


#Function for taking in arguments to read RClone and Letter config files
def read_input():
    #Check for 2 arguments, the script being called, and the file
    if len(sys.argv) < 3:
        print("Incorrect Command. Please use the following: python core.py <CONF file> <Config Letter>")
        sys.exit(1) #Stop/exit program 

    #sys.argv[0] is the script name already established
    #sys.argv[1] to grab file from parameter/arguemnt
    #sys.argv[2] to grab letter config
    config_path = sys.argv[1]
    config_letter = sys.argv[2]

    #Check if the file exists or not
    if not os.path.isfile(config_path):
        raise FileNotFoundError(f"Config file not found: {config_path}") #If not, raise exception

    #Return file to main to run program
    return config_path, config_letter


#Function for taking in argument to read established letter
def read_letter(file):
    with open(file, "r") as f:
        letter = f.read().strip() #Read the established letter

    #If greater than 1 character, raise error
    if len(letter) != 1 or not letter.isalpha():
        raise ValueError(f"Expected a single letter in {file}, got: {letter!r}")
    else:
        return letter #Else, return the letter to main


#MAIN
#=============================================================
if __name__ == "__main__":
    print("Running tests before starting the program...")

    #Load tests in from the check script
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromModule(check)
    
    #Run the tests and capture the result object
    # exit=False ensures the script doesn't close immediately
    runner = unittest.TextTestRunner(verbosity=1)
    result = runner.run(suite)
    
    #Check if everything passed
    if result.wasSuccessful():
        print("\nAll tests passed! Proceeding with the rest of the program...\n")
        print("Application is now running...")  
    else:
        print(f"\nTests failed! "f"({len(result.failures)} failures, "f"{len(result.errors)} errors)",file=sys.stderr,)
        sys.exit(1)


    #Processing file info
    #=============================================================

    #Grabbing data from arguments
    rclone_config, letter_config = read_input()
    letter = read_letter(letter_config)

    #Searching for drive info
    drive_name = search.get_mount_name(rclone_config)
    drive_type = search.get_remote_type(rclone_config)

    print(drive_name)
    print(drive_type)
    print(letter)

    #Determine which mounting process should be ran based on drive type and mounting
    if drive_type == "drive":
        print("Running Google drive script")
        google_drive_mounting.main(rclone_config, drive_name, letter)
    elif drive_type == "s3":
        print("Running S3 Script")
        s3_mounting.main(rclone_config, drive_name, letter)
    else:
        print (f"Remote type {drive_type} is not supported yet!")
        sys.exit(1)

    #=============================================================