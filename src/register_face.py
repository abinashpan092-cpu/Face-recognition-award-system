import cv2
import os
from config import FACES_DIR
from src.face_utils import load_cascade, decode_base64_image, detect_faces, crop_face, get_largest_face

def register_face(name, frame=None, base64_image=None):
    """
    Register a face for a user.
    - Web mode:  pass base64_image (string from browser webcam)
    - CLI mode:  pass frame (numpy array from cv2.VideoCapture)
    
    Returns dict: { success, message, face_path }
    """
    try:
        # --- Load cascade ---
        cascade = load_cascade()

        # --- Get frame ---
        if base64_image:
            frame = decode_base64_image(base64_image)
        elif frame is None:
            return {"success": False, "message": "No image provided"}

        # --- Detect faces ---
        faces, gray = detect_faces(frame, cascade)

        if len(faces) == 0:
            return {"success": False, "message": "No face detected in image"}

        # --- Pick largest face ---
        x, y, w, h = get_largest_face(faces)
        face_img = crop_face(gray, x, y, w, h)

        # --- Create user folder ---
        user_folder = os.path.join(FACES_DIR, name.strip().replace(" ", "_"))
        os.makedirs(user_folder, exist_ok=True)

        # --- Save face image ---
        existing = len(os.listdir(user_folder))
        face_filename = f"face_{existing + 1}.jpg"
        face_path = os.path.join(user_folder, face_filename)
        cv2.imwrite(face_path, face_img)

        return {
            "success": True,
            "message": f"Face registered successfully for {name}",
            "face_path": face_path
        }

    except Exception as e:
        return {"success": False, "message": str(e)}