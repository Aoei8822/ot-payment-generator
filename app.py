"""Flask web app for OT ใบขวาง generation."""
import os
import uuid
import glob
from flask import Flask, render_template, request, jsonify, send_from_directory
from parser import parse_pdf
from calculator import calculate_ot, summarize
from excel_generator import generate_excel, THAI_MONTHS

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB

BASE_DIR = os.path.dirname(__file__)
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/convert", methods=["POST"])
def convert():
    if "pdf" not in request.files:
        return jsonify({"success": False, "error": "ไม่พบไฟล์ PDF"})

    f = request.files["pdf"]
    if not f.filename.lower().endswith(".pdf"):
        return jsonify({"success": False, "error": "กรุณาอัปโหลดไฟล์ PDF"})

    # Save uploaded PDF temporarily
    pdf_path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4().hex}.pdf")
    f.save(pdf_path)

    try:
        parsed = parse_pdf(pdf_path)

        if not parsed["days"]:
            return jsonify({"success": False, "error": "ไม่พบข้อมูลการลงเวลาในไฟล์ PDF"})

        days_with_ot = calculate_ot(parsed["days"])
        summary = summarize(days_with_ot)

        month = parsed["month"]
        year = parsed["year"]
        month_name = THAI_MONTHS.get(month, str(month))

        filename = f"ใบขวาง_OT_{month_name}_{year}.xlsx"
        output_path = os.path.join(OUTPUT_DIR, filename)
        generate_excel(parsed, days_with_ot, output_path)

        employee = parsed.get("employee_name") or "ไม่ระบุ"

        return jsonify({
            "success": True,
            "filename": filename,
            "employee": employee,
            "month_name": month_name,
            "year": year,
            "weekday_hours": summary["weekday_hours"],
            "holiday_hours": summary["holiday_hours"],
            "weekday_amount": summary["weekday_amount"],
            "holiday_amount": summary["holiday_amount"],
            "total_amount": summary["total_amount"],
        })

    except Exception as e:
        import traceback
        return jsonify({"success": False, "error": str(e), "detail": traceback.format_exc()})

    finally:
        try:
            os.remove(pdf_path)
        except Exception:
            pass


@app.route("/download/<path:filename>")
def download(filename):
    return send_from_directory(OUTPUT_DIR, filename, as_attachment=True)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
