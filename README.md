# Easy Drive

## About

EasyDrive is an application that helps users mount network drives to their computer. The focus of the application is simplicity and ease of use. It includes built in tutorials and descriptors that make the process as smooth as possible while alleviating as much of the mounting process from the user as possible. The application is made up of two parts. A simple front end Java based GUI that creates a configuration file, and back-end Python based implementation of RClone that uses the configuration file to then mount drives.

## Disclaimers and Acknowledgements 

* At the current moment, this application is limited in the types of drives that can be mounted. The currently supported drive types are: Google and S3
* While any and all communications, synching, and caching of files are encrypted via RClone, the configurations themselves containing all of the login information is NOT. We plan on finding a solution to encrypt it to ensure total security while using our application.

## Getting Started

These instructions will show you how to get a copy of the project up and running on your local machine for development and testing purposes. See deployment for notes on how to deploy the project on a live system.

### Prerequisites

The following items will be needed before Easy Drive can be used:

* [WinFSP](https://winfsp.dev/rel/)
* [Rclone](https://rclone.org/downloads/)
* [JavaJDK 27](https://www.oracle.com/java/technologies/downloads/)
* [JavaFX](https://openjfx.io/)
* [Python 3.14 or Above](https://www.python.org/downloads/)

* If you do not want to install these items separately, they will be provided in our installer

### Installing

To install Easy Drive, download the latest release of our application installer.
Afterwards, follow through the installer guide which will automatically install all files and necessary dependencies.

## General Usage

To use Easy Drive, simply open up the application and you will be given an option to view the **Tutorial**, **Mount**, and **Mounted Drives**

### General Mounting Process

* Press the **Mount** button
* Choose the type of drive that you would like to mount
* Choose the letter you would like your newly mounted drive to be assigned to
* Enter any other key items into the blank fields. *Key items  will vary based on the different requirements of your drive*.
* There will be an option to save everything into a CONFIG file once you are finished
* If you have saved a configuration before, you will be able to retrieve it in the list of *Saved Configurations*
* Whether you save the configurations or not, if everything is filled in, the application will attempt to reach out to the newly defined drive and mount it onto your system

#### How to Mount a Google Drive

* Press the *Mount* button
* Choose *Google Drive*

##### If you have saved a configuration before: 

You will be able to retrieve it in the list of *Saved Configurations*

##### If you are setting this as a new drive to access:

* Choose the letter you would like your newly mounted drive to be assigned to
* Enter in a name for your drive
* There will be an option to save everything into a CONFIG file once you are finished
* If you have saved a configuration before, you will be able to retrieve it in the list of *Saved Configurations*
* Whether you save the configurations or not, if everything is filled in, the application will attempt to reach out to the newly defined drive and mount it onto your system

* When attempting to access your Google Drive, a web browser will open
* You will be prompted to allow RClone to access your Google Account and your Drive
* Once you select *Allow*, the application will access your Google Drive, sync with the current files that you have stored, and mount it onto your system!

#### How to Mount an S3 Server

* Press the *Mount* button
* Choose *S3*

##### To mount an S3 will depend on the specific server being utilized by you or your organization

##### If you have saved a configuration before: 

You will be able to retrieve it in the list of *Saved Configurations*

##### If you are setting this as a new drive to access:

* Choose the letter you would like your newly mounted drive to be assigned to
* Enter in a name for your drive
* Enter in the Access Key associated with your S3 server. 
* Enter in the Secret Key associated with your Access Key.
* Access and Secret Keys are unique for each user
* Enter in the IP Address of your server followed by the port number

```
Example: http://192.168.0.10:8333
```

* There will be an option to save everything into a CONFIG file once you are finished
* If you have saved a configuration before, you will be able to retrieve it in the list of *Saved Configurations*
* Whether you save the configurations or not, if everything is filled in, the application will attempt to reach out to the newly defined drive and mount it onto your system


### How to Unmount a Drive
* Navigate to your **Mounted Drives**
* Pick one of the drives that you have previously mounted to your system. *This will not work with physically mounted drives, only drives mounted specifically from the application!*  
* Click the *Unmount* button
* Give the program one moment to fully disconnect your drive and it should have completely removed it from your file system!


## Built With

* [RClone](https://rclone.org/) - The framework used for accessing the drive resources and mounting the system
* [Python](https://www.python.org/) - For handling the communications between the backend and frontend
* [JavaFX](https://openjfx.io/) - Used for creating the frontend application and user input

## Authors

* **Connor Norton** - *Front End Developer*
* **Aiden Whelton** - *Front End Developer*
* **Peter Tran** - *Back End Developer*
* **Stephen Jones** - *Back End Developer*
* **Aiden Beldzik** - *Scibe/Documentor/Tester*

## License

[LICENSE.md](https://github.com/easydrive-files/readme/blob/main/LICENSE)

