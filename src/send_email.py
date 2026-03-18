import smtplib
import os
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from config import SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, EMAIL_FROM

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def send_certificate_email(recipient_email, recipient_name, award_title, cert_path):
    """
    Send a certificate to the recipient via email.

    Returns dict: { success, message }
    """
    try:
        # --- Check SMTP settings ---
        if not SMTP_USER or not SMTP_PASSWORD:
            return {
                "success": False,
                "message": "Email not configured. Please set SMTP_USER and SMTP_PASSWORD in config.py"
            }

        # --- Check certificate file exists ---
        if not os.path.exists(cert_path):
            return {
                "success": False,
                "message": f"Certificate file not found: {cert_path}"
            }

        # --- Build email ---
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"Your Certificate — {award_title}"
        msg["From"]    = EMAIL_FROM
        msg["To"]      = recipient_email

        # --- Plain text body ---
        text_body = f"""
Dear {recipient_name},

Congratulations! You have been awarded:
{award_title}

Please find your certificate attached to this email.

Best regards,
FRAS v3.0 — Face Recognition Award System
        """.strip()

        # --- HTML body ---
        html_body = f"""
<html>
<body style="background:#03080F; color:#ffffff; font-family:Arial, sans-serif; padding:40px;">
    <div style="max-width:600px; margin:auto; border:1px solid #C8A84B; padding:40px; border-radius:8px;">
        <h1 style="color:#C8A84B; text-align:center;">Congratulations!</h1>
        <p style="font-size:18px; text-align:center;">Dear <strong style="color:#00D4FF;">{recipient_name}</strong>,</p>
        <p style="text-align:center;">You have been awarded:</p>
        <h2 style="color:#00E5A0; text-align:center;">{award_title}</h2>
        <p style="text-align:center;">Please find your certificate attached to this email.</p>
        <hr style="border-color:#C8A84B; margin:30px 0;">
        <p style="color:#888; text-align:center; font-size:12px;">
            FRAS v3.0 — Face Recognition Award System
        </p>
    </div>
</body>
</html>
        """.strip()

        msg.attach(MIMEText(text_body, "plain"))
        msg.attach(MIMEText(html_body, "html"))

        # --- Attach certificate ---
        with open(cert_path, "rb") as f:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition",
                f"attachment; filename={os.path.basename(cert_path)}"
            )
            msg.attach(part)

        # --- Send email ---
        logger.info(f"Sending email to {recipient_email}...")
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SMTP_USER, recipient_email, msg.as_string())

        logger.info(f"Email sent successfully to {recipient_email}")
        return {
            "success": True,
            "message": f"Certificate emailed successfully to {recipient_email}"
        }

    except Exception as e:
        logger.error(f"Email sending failed: {e}")
        return {"success": False, "message": str(e)}

def send_qr_email(recipient_email, recipient_name, award_title, qr_path, verify_url):
    """
    Send QR code to user after registration.
    They scan this QR to open the face verify page.
    """
    try:
        if not SMTP_USER or not SMTP_PASSWORD:
            return {
                "success": False,
                "message": "Email not configured"
            }

        if not os.path.exists(qr_path):
            return {
                "success": False,
                "message": f"QR file not found: {qr_path}"
            }

        msg            = MIMEMultipart("alternative")
        msg["Subject"] = f"Your Verification QR Code — {award_title}"
        msg["From"]    = EMAIL_FROM
        msg["To"]      = recipient_email

        # --- Plain text ---
        text_body = f"""
Dear {recipient_name},

You have been registered for: {award_title}

To claim your certificate, scan the QR code attached to this email.

Steps:
1. Open this email on your phone
2. Scan the attached QR code
3. Allow camera access
4. Look into the camera
5. Your certificate will be generated automatically!

Verify link: {verify_url}

Best regards,
FRAS v3.0 — Face Recognition Award System
        """.strip()

        # --- HTML body ---
        html_body = f"""
<html>
<body style="background:#03080F; color:#ffffff; font-family:Arial, sans-serif; padding:40px;">
    <div style="max-width:600px; margin:auto; border:1px solid #C8A84B; padding:40px; border-radius:8px;">

        <h1 style="color:#C8A84B; text-align:center; letter-spacing:3px;">FRAS v3.0</h1>
        <p style="text-align:center; color:#888; font-size:13px; letter-spacing:2px;">
            FACE RECOGNITION AWARD SYSTEM
        </p>

        <hr style="border-color:#C8A84B; margin:24px 0;">

        <p style="font-size:16px;">Dear <strong style="color:#00D4FF;">{recipient_name}</strong>,</p>
        <p style="color:#aaa;">You have been registered for:</p>
        <h2 style="color:#00E5A0; text-align:center; margin:20px 0;">{award_title}</h2>

        <div style="background:#0A1520; border:1px solid #00D4FF; padding:24px; text-align:center; margin:24px 0; border-radius:4px;">
            <p style="color:#00D4FF; font-size:13px; letter-spacing:2px; margin-bottom:12px;">
                📱 SCAN THE QR CODE BELOW
            </p>
            <p style="color:#aaa; font-size:13px;">
                Scan with your phone camera to verify your face and unlock your certificate
            </p>
        </div>

        <div style="text-align:center; margin:24px 0;">
            <p style="color:#888; font-size:12px;">Or click this link:</p>
            <a href="{verify_url}" style="color:#C8A84B;">{verify_url}</a>
        </div>

        <div style="background:#0A1520; border:1px solid #333; padding:16px; border-radius:4px; margin-top:24px;">
            <p style="color:#888; font-size:13px; margin:0 0 8px 0;">
                <strong style="color:#fff;">How to use:</strong>
            </p>
            <p style="color:#aaa; font-size:13px; margin:4px 0;">1. Scan the QR code with your phone</p>
            <p style="color:#aaa; font-size:13px; margin:4px 0;">2. Allow camera access when prompted</p>
            <p style="color:#aaa; font-size:13px; margin:4px 0;">3. Look into the camera</p>
            <p style="color:#aaa; font-size:13px; margin:4px 0;">4. Certificate unlocks automatically ✓</p>
        </div>

        <hr style="border-color:#333; margin:24px 0;">
        <p style="color:#555; text-align:center; font-size:11px;">
            FRAS v3.0 — Face Recognition Award System
        </p>
    </div>
</body>
</html>
        """.strip()

        msg.attach(MIMEText(text_body, "plain"))
        msg.attach(MIMEText(html_body, "html"))

        # --- Attach QR image ---
        with open(qr_path, "rb") as f:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition",
                f"attachment; filename=verify_qr_{recipient_name.replace(' ', '_')}.png"
            )
            msg.attach(part)

        # --- Send ---
        logger.info(f"Sending QR email to {recipient_email}...")
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SMTP_USER, recipient_email, msg.as_string())

        logger.info(f"QR email sent to {recipient_email}")
        return {
            "success": True,
            "message": f"QR code emailed to {recipient_email}"
        }

    except Exception as e:
        logger.error(f"QR email failed: {e}")
        return {"success": False, "message": str(e)}

def send_qr_email(recipient_email, recipient_name, award_title, qr_path, verify_url):
    """
    Send QR code to user after registration.
    They scan this QR to verify face and unlock certificate.
    """
    try:
        if not SMTP_USER or not SMTP_PASSWORD:
            return {"success": False, "message": "Email not configured"}

        if not os.path.exists(qr_path):
            return {"success": False, "message": f"QR file not found: {qr_path}"}

        msg            = MIMEMultipart("alternative")
        msg["Subject"] = f"Your Verification QR Code — {award_title}"
        msg["From"]    = EMAIL_FROM
        msg["To"]      = recipient_email

        html_body = f"""
<html>
<body style="background:#03080F; color:#ffffff; font-family:Arial, sans-serif; padding:40px;">
    <div style="max-width:600px; margin:auto; border:1px solid #C8A84B; padding:40px; border-radius:8px;">
        <h1 style="color:#C8A84B; text-align:center; letter-spacing:3px;">FRAS v3.0</h1>
        <hr style="border-color:#C8A84B; margin:24px 0;">
        <p style="font-size:16px;">Dear <strong style="color:#00D4FF;">{recipient_name}</strong>,</p>
        <p style="color:#aaa;">You have been registered for:</p>
        <h2 style="color:#00E5A0; text-align:center; margin:20px 0;">{award_title}</h2>
        <div style="background:#0A1520; border:1px solid #00D4FF; padding:24px; text-align:center; margin:24px 0; border-radius:4px;">
            <p style="color:#00D4FF; font-size:13px; letter-spacing:2px; margin-bottom:12px;">
                📱 SCAN THE QR CODE ATTACHED BELOW
            </p>
            <p style="color:#aaa; font-size:13px;">
                Scan with your phone to verify your face and unlock your certificate
            </p>
        </div>
        <div style="background:#0A1520; border:1px solid #333; padding:16px; border-radius:4px; margin-top:24px;">
            <p style="color:#fff; font-size:13px; margin:0 0 8px 0;"><strong>How to use:</strong></p>
            <p style="color:#aaa; font-size:13px; margin:4px 0;">1. Open the attached QR image</p>
            <p style="color:#aaa; font-size:13px; margin:4px 0;">2. Scan it with your phone camera</p>
            <p style="color:#aaa; font-size:13px; margin:4px 0;">3. Allow camera access when prompted</p>
            <p style="color:#aaa; font-size:13px; margin:4px 0;">4. Look into the camera</p>
            <p style="color:#aaa; font-size:13px; margin:4px 0;">5. Certificate unlocks automatically ✓</p>
        </div>
        <p style="color:#555; text-align:center; font-size:12px; margin-top:24px;">
            Or open this link: <a href="{verify_url}" style="color:#C8A84B;">{verify_url}</a>
        </p>
        <hr style="border-color:#333; margin:24px 0;">
        <p style="color:#555; text-align:center; font-size:11px;">
            FRAS v3.0 — Face Recognition Award System
        </p>
    </div>
</body>
</html>
        """.strip()

        msg.attach(MIMEText(html_body, "html"))

        # --- Attach QR image ---
        with open(qr_path, "rb") as f:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition",
                f"attachment; filename=verify_qr_{recipient_name.replace(' ', '_')}.png"
            )
            msg.attach(part)

        # --- Send ---
        logger.info(f"Sending QR email to {recipient_email}...")
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SMTP_USER, recipient_email, msg.as_string())

        logger.info(f"QR email sent to {recipient_email}")
        return {"success": True, "message": f"QR code emailed to {recipient_email}"}

    except Exception as e:
        logger.error(f"QR email failed: {e}")
        return {"success": False, "message": str(e)}