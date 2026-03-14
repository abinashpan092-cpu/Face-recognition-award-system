import cv2
import os
import numpy as np
import logging
from config import FACES_DIR, MODEL_PATH

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def train_model():
    """
    Train the LBPH face recognizer using all saved face images.
    
    Returns dict: { success, message, people_count, image_count }
    """
    try:
        faces = []
        labels = []
        label_map = {}  # id -> name
        current_label = 0

        # --- Check faces directory exists and has data ---
        if not os.path.exists(FACES_DIR):
            return {"success": False, "message": "Faces directory not found"}

        user_folders = [f for f in os.listdir(FACES_DIR)
                        if os.path.isdir(os.path.join(FACES_DIR, f))]

        if len(user_folders) == 0:
            return {"success": False, "message": "No registered users found. Please register faces first"}

        skipped = 0

        # --- Loop through each user folder ---
        for user_name in user_folders:
            user_folder = os.path.join(FACES_DIR, user_name)
            image_files = [f for f in os.listdir(user_folder)
                           if f.endswith((".jpg", ".jpeg", ".png"))]

            if len(image_files) == 0:
                logger.warning(f"Skipping {user_name} — no images found")
                skipped += 1
                continue

            label_map[current_label] = user_name
            logger.info(f"Loading {len(image_files)} images for: {user_name}")

            for img_file in image_files:
                img_path = os.path.join(user_folder, img_file)
                img = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)

                if img is None:
                    logger.warning(f"Could not read image: {img_path}")
                    skipped += 1
                    continue

                faces.append(img)
                labels.append(current_label)

            current_label += 1

        if len(faces) == 0:
            return {"success": False, "message": "No valid face images found to train on"}

        # --- Train LBPH model ---
        logger.info(f"Training on {len(faces)} images from {len(label_map)} people...")
        recognizer = cv2.face.LBPHFaceRecognizer_create()
        recognizer.train(faces, np.array(labels))

        # --- Save model ---
        os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
        recognizer.save(MODEL_PATH)

        # --- Save label map ---
        label_map_path = MODEL_PATH.replace(".yml", "_labels.txt")
        with open(label_map_path, "w") as f:
            for label_id, name in label_map.items():
                f.write(f"{label_id}:{name}\n")

        logger.info("Model trained and saved successfully")

        return {
            "success": True,
            "message": "Model trained successfully",
            "people_count": len(label_map),
            "image_count": len(faces),
            "skipped": skipped
        }

    except Exception as e:
        logger.error(f"Training failed: {e}")
        return {"success": False, "message": str(e)}