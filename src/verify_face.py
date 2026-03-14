import cv2
import os
import logging
from config import MODEL_PATH, CONFIDENCE_THRESHOLD
from src.face_utils import (load_cascade, decode_base64_image,
                             detect_faces, crop_face, get_largest_face)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def load_label_map():
    """Load the label map from the saved text file."""
    label_map = {}
    label_map_path = MODEL_PATH.replace(".yml", "_labels.txt")

    if not os.path.exists(label_map_path):
        return label_map

    with open(label_map_path, "r") as f:
        for line in f:
            line = line.strip()
            if ":" in line:
                label_id, name = line.split(":", 1)
                label_map[int(label_id)] = name

    return label_map


def verify_face(frame=None, base64_image=None, threshold=None):
    """
    Verify a face against the trained model.
    - Web mode:  pass base64_image (string from browser webcam)
    - CLI mode:  pass frame (numpy array from cv2.VideoCapture)

    Returns dict: { success, matched, name, confidence, message }
    """
    try:
        # --- Use default threshold if not provided ---
        if threshold is None:
            threshold = CONFIDENCE_THRESHOLD

        # --- Check model exists ---
        if not os.path.exists(MODEL_PATH):
            return {
                "success": False,
                "matched": False,
                "message": "Model not found. Please train the model first"
            }

        # --- Load model ---
        recognizer = cv2.face.LBPHFaceRecognizer_create()
        recognizer.read(MODEL_PATH)

        # --- Load label map ---
        label_map = load_label_map()
        if not label_map:
            return {
                "success": False,
                "matched": False,
                "message": "Label map not found. Please retrain the model"
            }

        # --- Load cascade ---
        cascade = load_cascade()

        # --- Get frame ---
        if base64_image:
            frame = decode_base64_image(base64_image)
        elif frame is None:
            return {
                "success": False,
                "matched": False,
                "message": "No image provided"
            }

        # --- Detect faces ---
        faces, gray = detect_faces(frame, cascade)

        if len(faces) == 0:
            return {
                "success": True,
                "matched": False,
                "message": "No face detected in image"
            }

        # --- Pick largest face ---
        x, y, w, h = get_largest_face(faces)
        face_img   = crop_face(gray, x, y, w, h)

        # --- Predict ---
        label_id, confidence = recognizer.predict(face_img)
        name = label_map.get(label_id, "Unknown")

        logger.info(f"Prediction: {name}, Confidence: {confidence:.2f}")

        # --- Check confidence (lower = better in LBPH) ---
        if confidence <= threshold:
            return {
                "success":    True,
                "matched":    True,
                "name":       name,
                "confidence": round(confidence, 2),
                "message":    f"Face matched: {name} (confidence: {confidence:.2f})"
            }
        else:
            return {
                "success":    True,
                "matched":    False,
                "name":       "Unknown",
                "confidence": round(confidence, 2),
                "message":    f"Face not recognized (confidence: {confidence:.2f})"
            }

    except Exception as e:
        logger.error(f"Verification failed: {e}")
        return {
            "success": False,
            "matched": False,
            "message": str(e)
        }