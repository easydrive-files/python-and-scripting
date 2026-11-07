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

import check
import search
import unittest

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
        print(f"\n Tests failed! ({len(result.failures)} failures, {len(result.errors)} errors)")


    #MAIN PROGRAM
    #=============================================================

    drive_name = search.get_mount_name()
    drive_type = search.get_remote_type()

    print(drive_name)
    print(drive_type)


    #=============================================================


