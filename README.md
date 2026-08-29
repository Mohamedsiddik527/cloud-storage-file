Cloud File Storage System

A cloud-based file storage application built using Python and Flask API for uploading and managing files securely.

Features
Upload files to cloud storage.
Download stored files.
View uploaded files.
Delete files.
Validate uploaded files.
Basic access permissions.
Generate shareable download links.
Technologies Used
Python
Flask
Flask REST API
AWS S3
Boto3
How It Works
User uploads a file through the Flask API.
The file is validated.
The file is stored securely in AWS S3.
Users can view, download, or delete their files.
Shareable links can be generated for file downloads.
Run the Project

Install the required packages:

pip install -r requirements.txt


Run the Flask application:

python app.py


The API will run on:

http://localhost:5000

Project Goal

The main goal of this project is to provide a simple and secure cloud-based file storage system using Flask and AWS S3.
