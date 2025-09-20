import cv2
import os

# Create a video capture object to access the webcam
# 0 is the default camera
cam = cv2.VideoCapture(0)
cam.set(3, 640)  # set video width
cam.set(4, 480)  # set video height

# Load the pre-trained Haar Cascade classifier for face detection
face_detector = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

# Ask the user for a numeric user ID and ensure it's a number
while True:
    try:
        face_id = int(input('\n enter user id and press <return> ==>  '))
        break
    except ValueError:
        print("Invalid input. Please enter a number for the user ID.")

print("\n[INFO] Initializing face capture. Look at the camera and wait ...")

# Initialize sample face image count
count = 0

# Start a loop to capture images
while True:
    # Read a frame from the webcam
    ret, img = cam.read()

    # Convert the frame to grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Detect faces in the grayscale frame
    faces = face_detector.detectMultiScale(gray, 1.3, 5)

    for (x, y, w, h) in faces:
        # Draw a rectangle around the detected face
        cv2.rectangle(img, (x, y), (x+w, y+h), (255, 0, 0), 2)
        count += 1

        # Save the captured face to the dataset folder
        # The filename includes the user ID and the sample number
        file_path = f"media/dataset/User.{face_id}.{count}.jpg"
        cv2.imwrite(file_path, gray[y:y+h, x:x+w])

        # Display the video frame with the rectangle
        cv2.imshow('image', img)

    # Wait for 30ms, and if the 'ESC' key is pressed, stop the capture
    k = cv2.waitKey(30) & 0xff
    if k == 27:
        break
    # Stop after 30 samples are taken
    elif count >= 30:
        break

# Clean up
print("\n[INFO] Exiting Program and cleaning up.")
cam.release()
cv2.destroyAllWindows()