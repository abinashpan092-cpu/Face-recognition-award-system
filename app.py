import os
import uuid
import socket
import logging
from flask import Flask, request, jsonify, render_template, send_from_directory
from config import SECRET_KEY, DEBUG, PORT, HOST, DB_PATH, CERT_DIR, BASE_DIR
from src.send_email import send_certificate_email, send_qr_email
from src.register_face import register_face
from src.train_model import train_model
from src.verify_face import verify_face
from src.generate_certificate import generate_certificate
from src.generate_qr import generate_qr
import sqlite3

# --- Logging ---
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- App ---
app = Flask(__name__)
app.secret_key = SECRET_KEY

# ─────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

# ── Paste your ngrok URL here when running ngrok ──
# Example: NGROK_URL = "https://abc123.ngrok-free.app"
# Leave empty "" to use local IP instead
NGROK_URL = "https://tardy-malignly-dorothy.ngrok-free.dev"

# ─────────────────────────────────────────
# DATABASE
# ─────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    logger.info("Initializing database...")
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            email       TEXT NOT NULL,
            token       TEXT NOT NULL UNIQUE,
            award_title TEXT DEFAULT 'Outstanding Achievement',
            cert_path   TEXT DEFAULT '',
            registered  TEXT DEFAULT (datetime('now')),
            verified    INTEGER DEFAULT 0
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS logs (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            token        TEXT,
            name         TEXT,
            status       TEXT NOT NULL,
            confidence   REAL DEFAULT 0,
            reason       TEXT DEFAULT '',
            timestamp    TEXT DEFAULT (datetime('now'))
        )
    """)

    conn.commit()
    conn.close()
    logger.info("Database initialized successfully.")


# ─────────────────────────────────────────
# PAGES
# ─────────────────────────────────────────

@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")


@app.route("/verify/<token>")
def verify_qr_page(token):
    conn = get_db()
    user = conn.execute(
        "SELECT * FROM users WHERE token = ?", (token,)
    ).fetchone()
    conn.close()
    if not user:
        return render_template("verify_qr.html", error="Invalid QR code",
                               user=None, token=token)
    return render_template("verify_qr.html", user=dict(user),
                           token=token, error=None)


@app.route("/favicon.ico")
def favicon():
    return send_from_directory(
        os.path.join(app.root_path, "static"),
        "favicon.png", mimetype="image/png"
    )


@app.route("/certificates/<filename>")
def download_certificate(filename):
    return send_from_directory(CERT_DIR, filename)


@app.route("/qrcodes/<filename>")
def download_qr(filename):
    qr_dir = os.path.join(BASE_DIR, "data", "qrcodes")
    return send_from_directory(qr_dir, filename)


# ─────────────────────────────────────────
# API
# ─────────────────────────────────────────

@app.route("/api/v1/health")
def health():
    return jsonify({"status": "ok", "version": "3.0"})


@app.route("/api/v1/stats")
def stats():
    conn = get_db()
    total_users  = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    total_awards = conn.execute(
        "SELECT COUNT(*) FROM users WHERE verified = 1"
    ).fetchone()[0]
    conn.close()
    model_trained = os.path.exists(
        os.path.join(BASE_DIR, "data", "models", "lbph_model.yml")
    )
    return jsonify({
        "total_users":   total_users,
        "total_awards":  total_awards,
        "model_trained": model_trained
    })


@app.route("/api/v1/users")
def get_users():
    conn = get_db()
    users = conn.execute(
        "SELECT id, name, email, award_title, registered, verified FROM users"
    ).fetchall()
    conn.close()
    return jsonify([dict(u) for u in users])


@app.route("/api/v1/users/<int:user_id>", methods=["DELETE"])
def delete_user(user_id):
    conn = get_db()
    user = conn.execute(
        "SELECT * FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    if not user:
        conn.close()
        return jsonify({"success": False, "message": "User not found"}), 404
    import shutil
    face_folder = os.path.join(BASE_DIR, "data", "faces",
                               user["name"].replace(" ", "_"))
    if os.path.exists(face_folder):
        shutil.rmtree(face_folder)
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True, "message": "User deleted"})


@app.route("/api/v1/register_image", methods=["POST"])
def register_image():
    """Capture one face image — call multiple times for better accuracy."""
    try:
        data         = request.get_json()
        name         = data.get("name", "").strip()
        base64_image = data.get("image")

        if not name or not base64_image:
            return jsonify({"success": False,
                            "message": "name and image are required"}), 400

        result = register_face(name=name, base64_image=base64_image)
        return jsonify(result)

    except Exception as e:
        logger.error(f"Register image error: {e}")
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/api/v1/register", methods=["POST"])
def register():
    """Final registration — saves to DB, generates QR, sends email."""
    try:
        data         = request.get_json()
        name         = data.get("name", "").strip()
        email        = data.get("email", "").strip()
        base64_image = data.get("image")
        award_title  = data.get("award_title", "Outstanding Achievement").strip()

        if not name or not email or not base64_image:
            return jsonify({"success": False,
                            "message": "name, email and image are required"}), 400

        # --- Register face (save one more image) ---
        face_result = register_face(name=name, base64_image=base64_image)
        if not face_result["success"]:
            return jsonify(face_result), 400

        # --- Generate unique token ---
        token = str(uuid.uuid4())

        # --- Save user to DB ---
        conn = get_db()
        conn.execute(
            "INSERT INTO users (name, email, token, award_title) VALUES (?, ?, ?, ?)",
            (name, email, token, award_title)
        )
        conn.commit()
        conn.close()

        # --- Generate QR code ---
        # Use ngrok URL if set, else use local IP
        base_url  = NGROK_URL if NGROK_URL else f"http://{get_local_ip()}:5000"
        qr_result = generate_qr(name=name, token=token, base_url=base_url)

        # --- Send QR code email ---
        if qr_result["success"]:
            send_qr_email(
                recipient_email=email,
                recipient_name=name,
                award_title=award_title,
                qr_path=qr_result["qr_path"],
                verify_url=qr_result["verify_url"]
            )

        return jsonify({
            "success":    True,
            "message":    f"Registered successfully! QR code sent to {email}",
            "token":      token,
            "verify_url": qr_result.get("verify_url", "")
        })

    except Exception as e:
        logger.error(f"Register error: {e}")
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/api/v1/train", methods=["POST"])
def train():
    result = train_model()
    return jsonify(result)


@app.route("/api/v1/verify/<token>", methods=["POST"])
def verify(token):
    try:
        data         = request.get_json()
        base64_image = data.get("image")

        if not base64_image:
            return jsonify({"success": False,
                            "message": "No image provided"}), 400

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE token = ?", (token,)
        ).fetchone()

        if not user:
            conn.close()
            return jsonify({"success": False,
                            "message": "Invalid token"}), 404

        verify_result = verify_face(base64_image=base64_image)

        if not verify_result["success"]:
            conn.execute("""
                INSERT INTO logs (token, name, status, confidence, reason)
                VALUES (?, ?, ?, ?, ?)
            """, (token, user["name"], "DENIED",
                  verify_result.get("confidence", 0),
                  verify_result.get("message", "Verification error")))
            conn.commit()
            conn.close()
            return jsonify(verify_result), 400

        if not verify_result["matched"]:
            conn.execute("""
                INSERT INTO logs (token, name, status, confidence, reason)
                VALUES (?, ?, ?, ?, ?)
            """, (token, user["name"], "DENIED",
                  verify_result.get("confidence", 0),
                  "Face not recognized"))
            conn.commit()
            conn.close()
            return jsonify({
                "success": True,
                "matched": False,
                "message": "Face not recognized. Please try again."
            })

        detected_name = verify_result["name"]
        expected_name = user["name"].replace(" ", "_")

        if detected_name.lower() != expected_name.lower():
            conn.execute("""
                INSERT INTO logs (token, name, status, confidence, reason)
                VALUES (?, ?, ?, ?, ?)
            """, (token, user["name"], "DENIED",
                  verify_result.get("confidence", 0),
                  f"Name mismatch: detected {detected_name}"))
            conn.commit()
            conn.close()
            return jsonify({
                "success": True,
                "matched": False,
                "message": "Face recognized but does not match this QR code"
            })

        cert_result = generate_certificate(
            name=user["name"],
            award_title=user["award_title"]
        )

        if not cert_result["success"]:
            conn.close()
            return jsonify(cert_result), 500

        conn.execute("""
            INSERT INTO logs (token, name, status, confidence, reason)
            VALUES (?, ?, ?, ?, ?)
        """, (token, user["name"], "GRANTED",
              verify_result.get("confidence", 0),
              "Face matched successfully"))

        conn.execute(
            "UPDATE users SET verified = 1, cert_path = ? WHERE token = ?",
            (cert_result["cert_path"], token)
        )
        conn.commit()
        conn.close()

        return jsonify({
            "success":       True,
            "matched":       True,
            "name":          user["name"],
            "award_title":   user["award_title"],
            "message":       "Face verified! Certificate ready.",
            "cert_filename": cert_result["filename"]
        })

    except Exception as e:
        logger.error(f"Verify error: {e}")
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/api/v1/process_frame", methods=["POST"])
def process_frame():
    try:
        data         = request.get_json()
        base64_image = data.get("image")
        if not base64_image:
            return jsonify({"success": False,
                            "message": "No image provided"}), 400
        result = verify_face(base64_image=base64_image)
        return jsonify(result)
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/api/v1/certificate", methods=["POST"])
def certificate():
    try:
        data        = request.get_json()
        name        = data.get("name", "").strip()
        award_title = data.get("award_title", "Outstanding Achievement").strip()
        send_email  = data.get("send_email", False)

        if not name:
            return jsonify({"success": False,
                            "message": "Name is required"}), 400

        result = generate_certificate(name=name, award_title=award_title)

        if result["success"] and send_email:
            conn = get_db()
            user = conn.execute(
                "SELECT email FROM users WHERE name = ?", (name,)
            ).fetchone()
            conn.close()
            if user:
                send_certificate_email(
                    recipient_email=user["email"],
                    recipient_name=name,
                    award_title=award_title,
                    cert_path=result["cert_path"]
                )
        return jsonify(result)

    except Exception as e:
        logger.error(f"Certificate error: {e}")
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/api/v1/logs")
def get_logs():
    try:
        conn = get_db()
        logs = conn.execute(
            "SELECT * FROM logs ORDER BY timestamp DESC LIMIT 50"
        ).fetchall()
        conn.close()
        return jsonify([dict(l) for l in logs])
    except Exception as e:
        logger.error(f"Logs error: {e}")
        return jsonify([])


# ─────────────────────────────────────────
# RUN
# ─────────────────────────────────────────

if __name__ == "__main__":
    init_db()
    logger.info("Application context initialization complete.")
    app.run(host=HOST, port=PORT, debug=DEBUG)