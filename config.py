import os

# ─────────────────────────────────────────
# BASE
# ─────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ─────────────────────────────────────────
# FOLDER PATHS
# ─────────────────────────────────────────
DATA_DIR   = os.path.join(BASE_DIR, "data")
FACES_DIR  = os.path.join(DATA_DIR, "faces")
MODELS_DIR = os.path.join(DATA_DIR, "models")
CERT_DIR   = os.path.join(DATA_DIR, "certificates")
QR_DIR     = os.path.join(DATA_DIR, "qrcodes")

# ─────────────────────────────────────────
# FILE PATHS
# ─────────────────────────────────────────
MODEL_PATH = os.path.join(MODELS_DIR, "lbph_model.yml")
DB_PATH    = os.path.join(DATA_DIR,   "fras.db")

# ─────────────────────────────────────────
# FLASK
# ─────────────────────────────────────────
SECRET_KEY = "fras-secret-key-change-in-production"
DEBUG      = True
PORT       = 5000
HOST       = "0.0.0.0"

# ─────────────────────────────────────────
# UPLOAD
# ─────────────────────────────────────────
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB

# ─────────────────────────────────────────
# FACE RECOGNITION
# ─────────────────────────────────────────
CONFIDENCE_THRESHOLD = 60
MIN_FACE_SIZE        = (30, 30)
IMAGE_SIZE           = (200, 200)

# ─────────────────────────────────────────
# EMAIL (SMTP)
# ─────────────────────────────────────────
SMTP_HOST    = "smtp.gmail.com"
SMTP_PORT    = 587
SMTP_USER    = "suryansapatra200@gmail.com"
SMTP_PASSWORD = "anks pfwc wvcd wrog"
EMAIL_FROM   = "FRAS System <suryansapatra200@gmail.com>"

# ─────────────────────────────────────────
# AUTO CREATE FOLDERS
# ─────────────────────────────────────────
for _folder in [DATA_DIR, FACES_DIR, MODELS_DIR, CERT_DIR, QR_DIR]:
    os.makedirs(_folder, exist_ok=True)
