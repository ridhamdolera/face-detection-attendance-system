# Import the necessary libraries
import cv2
import os
import numpy as np
from PIL import Image

# Path to the folder containing face images
dataset_path = 'media/dataset'

# Create an instance of the LBPH Face Recognizer
recognizer = cv2.face.LBPHFaceRecognizer_create()

# Load the Haar Cascade classifier for detecting faces
detector = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

# This function gets the images and their student IDs
def getImagesAndLabels(path):
    # Get all file paths in the dataset folder
    imagePaths = [os.path.join(path, f) for f in os.listdir(path)]
    faceSamples = []
    ids = []

    # Loop through every image
    for imagePath in imagePaths:
        # Open the image and convert it to grayscale
        PIL_img = Image.open(imagePath).convert('L')
        img_numpy = np.array(PIL_img, 'uint8')

        # Get the student ID from the filename (e.g., User.1.10.jpg -> ID is 1)
        id = int(os.path.split(imagePath)[-1].split(".")[1])

        # Detect the face in the image
        faces = detector.detectMultiScale(img_numpy)

        # Add the face and its ID to our lists
        for (x, y, w, h) in faces:
            faceSamples.append(img_numpy[y:y+h, x:x+w])
            ids.append(id)
            
    return faceSamples, ids

print("\n[INFO] Training faces. This will take a moment...")
faces, ids = getImagesAndLabels(dataset_path)

# Train the recognizer model with our face images and their IDs
recognizer.train(faces, np.array(ids))

# Save the trained model to the 'media/trainer' folder
# Make sure you have created the media/trainer directory
recognizer.write('media/trainer/trainer.yml')

print(f"\n[INFO] {len(np.unique(ids))} faces trained. Model saved to trainer.yml.")