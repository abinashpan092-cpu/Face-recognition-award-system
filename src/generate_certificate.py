import os
import logging
from datetime import datetime
from config import CERT_DIR

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def generate_certificate(name, award_title):
    """
    Generate a certificate PDF for a user.
    Returns dict: { success, message, cert_path, filename }
    """
    try:
        os.makedirs(CERT_DIR, exist_ok=True)

        date_str  = datetime.now().strftime("%B %d, %Y")
        safe_name = name.strip().replace(" ", "_")
        filename  = f"certificate_{safe_name}_{datetime.now().strftime('%Y%m%d%H%M%S')}.pdf"
        cert_path = os.path.join(CERT_DIR, filename)

        result = _generate_with_reportlab(name, award_title, date_str, cert_path)

        if not result:
            logger.warning("ReportLab failed, trying Pillow fallback...")
            filename  = filename.replace(".pdf", ".png")
            cert_path = cert_path.replace(".pdf", ".png")
            result    = _generate_with_pillow(name, award_title, date_str, cert_path)

        if not result:
            return {"success": False, "message": "Certificate generation failed"}

        logger.info(f"Certificate generated: {cert_path}")
        return {
            "success":   True,
            "message":   f"Certificate generated for {name}",
            "cert_path": cert_path,
            "filename":  filename
        }

    except Exception as e:
        logger.error(f"Certificate generation error: {e}")
        return {"success": False, "message": str(e)}


def _generate_with_reportlab(name, award_title, date_str, cert_path):
    try:
        from reportlab.lib.pagesizes import landscape, A4
        from reportlab.lib import colors
        from reportlab.pdfgen import canvas

        c = canvas.Canvas(cert_path, pagesize=landscape(A4))
        width, height = landscape(A4)

        # --- Deep dark background ---
        c.setFillColor(colors.HexColor("#020810"))
        c.rect(0, 0, width, height, fill=True, stroke=False)

        # --- Outer gold border thick ---
        c.setStrokeColor(colors.HexColor("#C8A84B"))
        c.setLineWidth(6)
        c.rect(18, 18, width - 36, height - 36, fill=False, stroke=True)

        # --- Inner gold border thin ---
        c.setStrokeColor(colors.HexColor("#C8A84B"))
        c.setLineWidth(1.5)
        c.rect(30, 30, width - 60, height - 60, fill=False, stroke=True)

        # --- Corner decorations ---
        def draw_corner(x, y, flip_x=False, flip_y=False):
            c.setStrokeColor(colors.HexColor("#C8A84B"))
            c.setLineWidth(2)
            sx = -1 if flip_x else 1
            sy = -1 if flip_y else 1
            c.line(x, y, x + sx * 40, y)
            c.line(x, y, x, y + sy * 40)
            c.line(x + sx * 10, y + sy * 10, x + sx * 30, y + sy * 10)
            c.line(x + sx * 10, y + sy * 10, x + sx * 10, y + sy * 30)

        draw_corner(38, 38)
        draw_corner(width - 38, 38,           flip_x=True)
        draw_corner(38,         height - 38,  flip_y=True)
        draw_corner(width - 38, height - 38,  flip_x=True, flip_y=True)

        # --- Top decorative line with diamond ---
        c.setStrokeColor(colors.HexColor("#C8A84B"))
        c.setLineWidth(1)
        c.line(80, height - 80, width / 2 - 20, height - 80)
        c.line(width / 2 + 20, height - 80, width - 80, height - 80)

        # Diamond shape
        c.setFillColor(colors.HexColor("#C8A84B"))
        p = c.beginPath()
        p.moveTo(width / 2,      height - 68)
        p.lineTo(width / 2 + 12, height - 80)
        p.lineTo(width / 2,      height - 92)
        p.lineTo(width / 2 - 12, height - 80)
        p.close()
        c.drawPath(p, fill=True, stroke=False)

        # --- CERTIFICATE OF ACHIEVEMENT ---
        c.setFillColor(colors.HexColor("#C8A84B"))
        c.setFont("Helvetica-Bold", 11)
        c.drawCentredString(width / 2, height - 110,
            "C  E  R  T  I  F  I  C  A  T  E     O  F     A  C  H  I  E  V  E  M  E  N  T")

        # --- Subtitle line ---
        c.setStrokeColor(colors.HexColor("#C8A84B"))
        c.setLineWidth(0.5)
        c.line(120, height - 125, width - 120, height - 125)

        # --- "This certificate is proudly presented to" ---
        c.setFillColor(colors.HexColor("#8899AA"))
        c.setFont("Helvetica-Oblique", 13)
        c.drawCentredString(width / 2, height - 165,
            "This certificate is proudly presented to")

        # --- Star decorators ---
        c.setFillColor(colors.HexColor("#C8A84B"))
        c.setFont("Helvetica", 14)
        c.drawCentredString(width / 2 - 160, height - 215, "*")
        c.drawCentredString(width / 2 + 160, height - 215, "*")

        # --- NAME ---
        c.setFillColor(colors.HexColor("#00D4FF"))
        c.setFont("Helvetica-Bold", 48)
        c.drawCentredString(width / 2, height - 220, name.upper())

        # --- Underline below name ---
        name_width = c.stringWidth(name.upper(), "Helvetica-Bold", 48)
        c.setStrokeColor(colors.HexColor("#00D4FF"))
        c.setLineWidth(1)
        c.line(width / 2 - name_width / 2, height - 228,
               width / 2 + name_width / 2, height - 228)

        # --- "in recognition of" ---
        c.setFillColor(colors.HexColor("#8899AA"))
        c.setFont("Helvetica-Oblique", 13)
        c.drawCentredString(width / 2, height - 260,
            "in recognition of outstanding achievement in")

        # --- Award box ---
        award_box_y = height - 310
        c.setFillColor(colors.HexColor("#0A1520"))
        c.setStrokeColor(colors.HexColor("#00E5A0"))
        c.setLineWidth(1)
        c.roundRect(width / 2 - 220, award_box_y - 10, 440, 52, 4,
                    fill=True, stroke=True)

        # --- AWARD TITLE ---
        c.setFillColor(colors.HexColor("#00E5A0"))
        c.setFont("Helvetica-Bold", 22)
        c.drawCentredString(width / 2, award_box_y + 14, award_title.upper())

        # --- Divider ---
        c.setStrokeColor(colors.HexColor("#C8A84B"))
        c.setLineWidth(0.5)
        c.line(100, height - 345, width - 100, height - 345)

        # --- Left: Date ---
        c.setFillColor(colors.HexColor("#8899AA"))
        c.setFont("Helvetica", 10)
        c.drawCentredString(width / 4, height - 375, "DATE OF AWARD")
        c.setFillColor(colors.HexColor("#FFFFFF"))
        c.setFont("Helvetica-Bold", 13)
        c.drawCentredString(width / 4, height - 393, date_str)
        c.setStrokeColor(colors.HexColor("#C8A84B"))
        c.setLineWidth(0.5)
        c.line(width / 4 - 60, height - 400,
               width / 4 + 60, height - 400)

        # --- Center: Seal ---
        c.setStrokeColor(colors.HexColor("#C8A84B"))
        c.setLineWidth(1.5)
        c.circle(width / 2, height - 383, 28, fill=False, stroke=True)
        c.circle(width / 2, height - 383, 22, fill=False, stroke=True)
        c.setFillColor(colors.HexColor("#C8A84B"))
        c.setFont("Helvetica-Bold", 7)
        c.drawCentredString(width / 2, height - 380, "FRAS")
        c.drawCentredString(width / 2, height - 390, "VERIFIED")

        # --- Right: Authorized by ---
        c.setFillColor(colors.HexColor("#8899AA"))
        c.setFont("Helvetica", 10)
        c.drawCentredString(3 * width / 4, height - 375, "AUTHORIZED BY")
        c.setFillColor(colors.HexColor("#FFFFFF"))
        c.setFont("Helvetica-BoldOblique", 13)
        c.drawCentredString(3 * width / 4, height - 393, "FRAS System")
        c.setStrokeColor(colors.HexColor("#C8A84B"))
        c.setLineWidth(0.5)
        c.line(3 * width / 4 - 60, height - 400,
               3 * width / 4 + 60, height - 400)

        # --- Bottom line ---
        c.setStrokeColor(colors.HexColor("#C8A84B"))
        c.setLineWidth(1)
        c.line(80, 65, width - 80, 65)

        # --- Footer ---
        c.setFillColor(colors.HexColor("#C8A84B"))
        c.setFont("Helvetica", 9)
        c.drawCentredString(width / 2, 50,
            "F A C E   R E C O G N I T I O N   A W A R D   S Y S T E M     ·     F R A S   v 3 . 0")

        c.save()
        return True

    except Exception as e:
        logger.error(f"ReportLab error: {e}")
        return False


def _generate_with_pillow(name, award_title, date_str, cert_path):
    try:
        from PIL import Image, ImageDraw

        width, height = 1122, 794
        img  = Image.new("RGB", (width, height), color="#020810")
        draw = ImageDraw.Draw(img)

        draw.rectangle([18, 18, width - 18, height - 18], outline="#C8A84B", width=4)
        draw.rectangle([30, 30, width - 30, height - 30], outline="#C8A84B", width=1)
        draw.text((width // 2, 80),  "CERTIFICATE OF ACHIEVEMENT", fill="#C8A84B", anchor="mm")
        draw.text((width // 2, 220), "This certificate is proudly presented to", fill="#8899AA", anchor="mm")
        draw.text((width // 2, 300), name.upper(),       fill="#00D4FF", anchor="mm")
        draw.text((width // 2, 370), "in recognition of outstanding achievement in", fill="#8899AA", anchor="mm")
        draw.text((width // 2, 440), award_title.upper(), fill="#00E5A0", anchor="mm")
        draw.text((width // 2, 520), f"Awarded on: {date_str}", fill="#FFFFFF", anchor="mm")
        draw.text((width // 2, 720), "Face Recognition Award System — FRAS v3.0", fill="#C8A84B", anchor="mm")

        img.save(cert_path)
        return True

    except Exception as e:
        logger.error(f"Pillow error: {e}")
        return False