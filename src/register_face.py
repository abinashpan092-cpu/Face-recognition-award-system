import cv2
import os
import logging
from config import FACES_DIR
from src.face_utils import (load_cascade, decode_base64_image,
                             detect_faces, crop_face, get_largest_face)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MAX_IMAGES_PER_PERSON = 10  # capture up to 10 images per person


def register_face(name, frame=None, base64_image=None):
    """
    Register a face for a user.
    Captures multiple images per person for better accuracy.
    Returns dict: { success, message, face_path, image_count }
    """
    try:
        cascade = load_cascade()

        if base64_image:
            frame = decode_base64_image(base64_image)
        elif frame is None:
            return {"success": False, "message": "No image provided"}

        faces, gray = detect_faces(frame, cascade)

        if len(faces) == 0:
            return {"success": False, "message": "No face detected in image"}

        x, y, w, h = get_largest_face(faces)
        face_img = crop_face(gray, x, y, w, h)

        # --- Create user folder ---
        user_folder = os.path.join(
            FACES_DIR, name.strip().replace(" ", "_")
        )
        os.makedirs(user_folder, exist_ok=True)

        # --- Check existing image count ---
        existing = [
            f for f in os.listdir(user_folder)
            if f.endswith((".jpg", ".jpeg", ".png"))
        ]
        current_count = len(existing)

        if current_count >= MAX_IMAGES_PER_PERSON:
            return {
                "success": True,
                "message": f"Max images reached ({MAX_IMAGES_PER_PERSON}). Already well registered!",
                "face_path": user_folder,
                "image_count": current_count,
                "max_reached": True
            }

        # --- Save face image ---
        face_filename = f"face_{current_count + 1}.jpg"
        face_path = os.path.join(user_folder, face_filename)
        cv2.imwrite(face_path, face_img)

        new_count = current_count + 1
        logger.info(f"Saved face {new_count}/{MAX_IMAGES_PER_PERSON} for {name}")

        return {
            "success":     True,
            "message":     f"Face {new_count}/{MAX_IMAGES_PER_PERSON} captured for {name}",
            "face_path":   face_path,
            "image_count": new_count,
            "max_reached": new_count >= MAX_IMAGES_PER_PERSON
        }

    except Exception as e:
        logger.error(f"Registration failed: {e}")
        return {"success": False, "message": str(e)}