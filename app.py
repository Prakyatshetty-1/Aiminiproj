"""
Flask backend for the OCR Web UI.
Exposes an /api/extract endpoint that accepts an image upload
and returns the extracted text using the engines in python.py.
"""

import os
import uuid
import tempfile
from pathlib import Path

from flask import Flask, request, jsonify, send_from_directory

# Import the extraction function from the existing module
from importlib import import_module

# python.py is not a great module name — import it dynamically
import importlib.util
spec = importlib.util.spec_from_file_location("ocr_module", Path(__file__).parent / "python.py")
ocr_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ocr_module)

extract_text = ocr_module.extract_text

app = Flask(__name__, static_folder="static")

UPLOAD_DIR = Path(tempfile.gettempdir()) / "ocr_uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp"}


@app.route("/")
def index():
    return send_from_directory(".", "index.html")


@app.route("/style.css")
def css():
    return send_from_directory(".", "style.css")


@app.route("/script.js")
def js():
    return send_from_directory(".", "script.js")


@app.route("/api/extract", methods=["POST"])
def api_extract():
    if "image" not in request.files:
        return jsonify({"error": "No image uploaded"}), 400

    file = request.files["image"]
    if file.filename == "":
        return jsonify({"error": "Empty filename"}), 400

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        return jsonify({"error": f"Unsupported format '{ext}'. Supported: {ALLOWED_EXTENSIONS}"}), 400

    engine = request.form.get("engine", "easyocr")
    mode = request.form.get("mode", "printed")

    if engine not in ("easyocr", "trocr"):
        return jsonify({"error": "Invalid engine. Use 'easyocr' or 'trocr'."}), 400
    if mode not in ("printed", "handwritten", "large"):
        return jsonify({"error": "Invalid mode."}), 400

    # Save to a temp file with a safe random name
    safe_name = f"{uuid.uuid4().hex}{ext}"
    save_path = UPLOAD_DIR / safe_name

    try:
        file.save(str(save_path))
        text = extract_text(str(save_path), mode=mode, engine=engine)
        return jsonify({"text": text.strip() if text.strip() else "(no text detected)"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        # Clean up temp file
        if save_path.exists():
            save_path.unlink()


if __name__ == "__main__":
    print("\n  OCR Web UI running at  http://localhost:5000\n")
    app.run(debug=True, host="0.0.0.0", port=5000)
