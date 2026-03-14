import cv2
import numpy as np
import base64
from config import MIN_FACE_SIZE, IMAGE_SIZE

# Load the face cascade classifier
def load_cascade():
    cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    cascade = cv2.CascadeClassifier(cascade_path)
    if cascade.empty():
        raise RuntimeError("Failed to load face cascade classifier")
    return cascade

# Decode a base64 image string into a numpy array (OpenCV format)
def decode_base64_image(base64_string):
    try:
        # Remove data URL prefix if present (e.g. "data:image/jpeg;base64,")
        if "," in base64_string:
            base64_string = base64_string.split(",")[1]
        img_bytes = base64.b64decode(base64_string)
        np_arr = np.frombuffer(img_bytes, np.uint8)
        frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        return frame
    except Exception as e:
        raise ValueError(f"Failed to decode base64 image: {e}")

# Detect faces in a frame, return list of (x, y, w, h)
def detect_faces(frame, cascade):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = cascade.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=MIN_FACE_SIZE
    )
    return faces, gray

# Crop and resize a single face from the frame
def crop_face(gray, x, y, w, h):
    face = gray[y:y+h, x:x+w]
    face = cv2.resize(face, IMAGE_SIZE)
    return face

# Pick the largest face from a list of detected faces
def get_largest_face(faces):
    if len(faces) == 0:
        return None
    largest = max(faces, key=lambda f: f[2] * f[3])  # w * h
    return largest