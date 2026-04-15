"""
Text Extraction from Images (No API Key Required)

Engines:
  - easyocr   : EasyOCR - best for screenshots, documents, multi-line text
  - trocr     : TrOCR (Microsoft) - single-line transformer OCR

TrOCR Models:
  - microsoft/trocr-base-printed     - printed/typed text
  - microsoft/trocr-base-handwritten - handwritten text
  - microsoft/trocr-large-printed    - printed text (higher accuracy)

Install dependencies:
    pip install torch torchvision transformers pillow numpy easyocr

Usage:
    python python.py <image_path> [--engine easyocr|trocr] [--mode printed|handwritten|large]
    python python.py document.png                        # uses easyocr (default)
    python python.py document.png --engine trocr         # uses TrOCR
    python python.py notes.jpg --mode handwritten        # TrOCR handwritten
    python python.py scan.png --mode large --output result.txt
"""

import sys
import argparse
from pathlib import Path


# ── Dependency check ──────────────────────────────────────────────────────────
def check_dependencies():
    missing = []
    for pkg, install_name in [("torch", "torch torchvision"), ("transformers", "transformers"), ("PIL", "pillow")]:
        try:
            __import__(pkg)
        except ImportError:
            missing.append(install_name)
    if missing:
        print("Missing dependencies. Install with:")
        print(f"  pip install {' '.join(missing)}")
        sys.exit(1)

check_dependencies()

# ── Imports ───────────────────────────────────────────────────────────────────
import torch
from PIL import Image
from transformers import TrOCRProcessor, VisionEncoderDecoderModel


SUPPORTED_FORMATS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp"}

MODEL_MAP = {
    "printed":     "microsoft/trocr-base-printed",
    "handwritten": "microsoft/trocr-base-handwritten",
    "large":       "microsoft/trocr-large-printed",
}


# ── Model loader (cached) ─────────────────────────────────────────────────────
_cache: dict = {}

def load_model(mode: str = "printed"):
    model_name = MODEL_MAP.get(mode, MODEL_MAP["printed"])
    if model_name in _cache:
        return _cache[model_name]

    print(f"Loading model  : {model_name}")
    print("First run downloads ~1-2 GB — cached locally for future use.")

    # The large model repo lacks processor files; reuse the base-printed processor
    processor_name = "microsoft/trocr-base-printed" if mode == "large" else model_name
    processor = TrOCRProcessor.from_pretrained(processor_name)
    model     = VisionEncoderDecoderModel.from_pretrained(model_name)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(device)
    model.eval()

    _cache[model_name] = (processor, model, device)
    print(f"Model ready on : {device.upper()}\n")
    return processor, model, device


# ── Image utilities ───────────────────────────────────────────────────────────
def preprocess_image(img: Image.Image) -> Image.Image:
    """Convert to RGB and cap size to speed up inference."""
    if img.mode != "RGB":
        img = img.convert("RGB")
    max_dim = 2000
    w, h = img.size
    if max(w, h) > max_dim:
        scale = max_dim / max(w, h)
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    return img


def split_into_lines(img: Image.Image, min_height: int = 20) -> list:
    """
    Horizontal projection profile to detect and crop individual text lines.
    Falls back to the whole image when numpy is absent or no lines found.
    """
    try:
        import numpy as np
    except ImportError:
        return [img]

    gray    = img.convert("L")
    arr     = 255 - np.array(gray)          # invert so text pixels are bright
    row_sum = arr.sum(axis=1)

    threshold = max(row_sum.max() * 0.05, 1)
    in_line   = row_sum > threshold

    lines, start, inside = [], 0, False
    for i, val in enumerate(in_line):
        if val and not inside:
            start, inside = i, True
        elif not val and inside:
            if (i - start) >= min_height:
                lines.append((start, i))
            inside = False
    if inside and (len(in_line) - start) >= min_height:
        lines.append((start, len(in_line)))

    if not lines:
        return [img]

    pad = 4
    crops = []
    for (y0, y1) in lines:
        crops.append(img.crop((0, max(0, y0 - pad), img.width, min(img.height, y1 + pad))))
    return crops


# ── Core inference ────────────────────────────────────────────────────────────
def run_trocr(processor, model, device, img: Image.Image) -> str:
    pixel_values = processor(images=img, return_tensors="pt").pixel_values.to(device)
    with torch.no_grad():
        ids = model.generate(
            pixel_values,
            max_new_tokens=128,
            num_beams=4,
            early_stopping=True,
        )
    return processor.batch_decode(ids, skip_special_tokens=True)[0].strip()


# ── EasyOCR engine ────────────────────────────────────────────────────────────
_easyocr_reader = {}

def extract_text_easyocr(image_path: str) -> str:
    import easyocr
    lang = "en"
    if lang not in _easyocr_reader:
        print("Loading EasyOCR model (first run downloads ~100 MB)…")
        _easyocr_reader[lang] = easyocr.Reader([lang], gpu=torch.cuda.is_available())
        print("EasyOCR ready.\n")
    reader = _easyocr_reader[lang]
    results = reader.readtext(image_path, detail=0, paragraph=True)
    return "\n".join(results)


# ── Public API ────────────────────────────────────────────────────────────────
def extract_text(image_path: str, mode: str = "printed", line_mode: bool = True,
                 engine: str = "easyocr") -> str:
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {image_path}")
    if path.suffix.lower() not in SUPPORTED_FORMATS:
        raise ValueError(f"Unsupported format '{path.suffix}'. Supported: {SUPPORTED_FORMATS}")

    if engine == "easyocr":
        return extract_text_easyocr(image_path)

    # TrOCR engine
    img = preprocess_image(Image.open(image_path))
    processor, model, device = load_model(mode)

    line_crops = split_into_lines(img) if line_mode else [img]
    print(f"Processing {len(line_crops)} line(s)…")

    results = []
    for i, crop in enumerate(line_crops, 1):
        text = run_trocr(processor, model, device, crop)
        if text:
            results.append(text)
        if len(line_crops) > 1:
            preview = text[:70] + ("…" if len(text) > 70 else "")
            print(f"  [{i:>3}/{len(line_crops)}] {preview}")

    return "\n".join(results)


# ── CLI ───────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description="Transformer OCR — extract text from images without any API key"
    )
    parser.add_argument("image",
        help="Path to the input image")
    parser.add_argument("--engine", choices=["easyocr", "trocr"],
        default="easyocr",
        help="OCR engine  (default: easyocr)")
    parser.add_argument("--mode", choices=["printed", "handwritten", "large"],
        default="printed",
        help="TrOCR model mode  (default: printed)")
    parser.add_argument("--no-line-split", action="store_true",
        help="Treat the whole image as one line (skip line detection, trocr only)")
    parser.add_argument("--output", "-o", default=None,
        help="Output text file  (default: <image>_extracted.txt)")
    args = parser.parse_args()

    print(f"\nImage  : {args.image}")
    print(f"Engine : {args.engine}")
    if args.engine == "trocr":
        print(f"Mode   : {args.mode}")

    try:
        text = extract_text(args.image, mode=args.mode,
                            line_mode=not args.no_line_split,
                            engine=args.engine)
    except (FileNotFoundError, ValueError) as e:
        print(f"\nError: {e}")
        sys.exit(1)

    # Display
    print("\n" + "=" * 60)
    print("EXTRACTED TEXT")
    print("=" * 60)
    print(text.strip() if text.strip() else "(no text detected)")
    print("=" * 60)

    # Save
    out_path = args.output or (Path(args.image).stem + "_extracted.txt")
    Path(out_path).write_text(text, encoding="utf-8")
    print(f"\nSaved to: {out_path}")


if __name__ == "__main__":
    main()