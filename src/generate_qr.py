import os
import qrcode
import logging
from config import BASE_DIR

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

QR_DIR = os.path.join(BASE_DIR, "data", "qrcodes")


def generate_qr(name, token, base_url):
    """
    Generate a QR code that links to the verify page.

    - name     : user's name (used for filename)
    - token    : unique token for this user (stored in DB)
    - base_url : your app's base URL e.g. http://127.0.0.1:5000

    Returns dict: { success, message, qr_path, filename, verify_url }
    """
    try:
        os.makedirs(QR_DIR, exist_ok=True)

        # --- Build verify URL ---
        verify_url = f"{base_url}/verify/{token}"

        # --- Generate QR code ---
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=10,
            border=4
        )
        qr.add_data(verify_url)
        qr.make(fit=True)

        # --- Style: dark background, gold color ---
        img = qr.make_image(
            fill_color="#C8A84B",
            back_color="#03080F"
        )

        # --- Save QR image ---
        safe_name = name.strip().replace(" ", "_")
        filename = f"qr_{safe_name}_{token[:8]}.png"
        qr_path = os.path.join(QR_DIR, filename)
        img.save(qr_path)

        logger.info(f"QR code generated: {qr_path}")
        logger.info(f"Verify URL: {verify_url}")

        return {
            "success": True,
            "message": f"QR code generated for {name}",
            "qr_path": qr_path,
            "filename": filename,
            "verify_url": verify_url
        }

    except Exception as e:
        logger.error(f"QR generation failed: {e}")
        return {"success": False, "message": str(e)}
