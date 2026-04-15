# OCR Text Extractor

Extract text from images using **EasyOCR** and **TrOCR** — no API key required!

This project provides both a **command-line interface (CLI)** and a **web UI** for optical character recognition (OCR) on images.

---

## 🎯 Project Overview

This OCR tool supports two powerful recognition engines:

- **EasyOCR**: Best for multi-line text, documents, and screenshots
- **TrOCR (Microsoft Transformer OCR)**: Single-line transformer-based model with specialized modes:
  - `printed` — for typed/printed text
  - `handwritten` — for handwritten text
  - `large` — for higher accuracy (larger model)

All processing happens **locally** on your machine — no cloud API calls, no API keys needed.

---

## 🏗️ Project Architecture

```
aiminiproj/
├── python.py           # Core OCR extraction logic (CLI + library)
├── app.py              # Flask backend serving the web UI
├── index.html          # Web UI frontend
├── style.css           # Styling for web UI
├── script.js           # Frontend JavaScript for interactivity
└── README.md           # This file
```

### Data Flow

```
User Input (Image)
       ↓
   ┌───────────────────────────────┐
   │                               │
┌──▼───────┐              ┌────────▼──────┐
│  CLI     │              │   Web UI       │
│(python.py)│              │ (Flask + HTML) │
└──┬───────┘              └────────┬───────┘
   │                               │
   └──────────────┬────────────────┘
                  ↓
        ┌─────────────────────┐
        │  extract_text()     │
        │  (python.py)        │
        └──────┬────────┬─────┘
               │        │
          ┌────▼──┐ ┌───▼──────┐
          │EasyOCR│ │TrOCR     │
          └────┬──┘ └───┬──────┘
               │        │
          ┌────▼────────▼───┐
          │ Extracted Text  │
          │ (displayed/saved)│
          └─────────────────┘
```

---

## 🚀 Getting Started

### Installation

1. **Clone/download the project**
   ```bash
   cd aiminiproj
   ```

2. **Install dependencies**
   ```bash
   pip install torch torchvision transformers pillow numpy easyocr flask
   ```

   **Note**: First run downloads ~1-2 GB for model files (cached locally for future use)

### Usage

#### CLI Mode

**Extract text from an image:**
```bash
python python.py image.jpg
```

**Specify an OCR engine:**
```bash
python python.py document.png --engine easyocr      # default
python python.py document.png --engine trocr         # Transformer-based
```

**For TrOCR, choose a mode:**
```bash
python python.py notes.jpg --mode handwritten        # For handwritten text
python python.py scan.png --mode large              # For higher accuracy
```

**Save output to a specific file:**
```bash
python python.py image.jpg --output result.txt
```

**Treat entire image as one line (skip line detection):**
```bash
python python.py image.jpg --no-line-split
```

#### Web UI Mode

**Start the Flask server:**
```bash
python app.py
```

Then open your browser to: **http://localhost:5000**

Features:
- Drag & drop image upload
- Live preview of selected image
- Choose OCR engine (EasyOCR or TrOCR)
- Select TrOCR mode (printed, handwritten, large)
- Copy extracted text to clipboard
- Download results as `.txt` file

---

## 📋 Detailed Flow

### 1. **CLI Workflow** (`python.py`)

```
Input: Image File
  ↓
Parse Arguments (engine, mode, output file)
  ↓
Load Image & Preprocess
  - Convert to RGB
  - Resize if too large (cap at 2000px)
  ↓
Choose Engine
  ├─ EasyOCR:
  │   ├─ Load Reader (first run: ~100 MB)
  │   ├─ Run readtext() on full image
  │   └─ Return paragraphs
  │
  └─ TrOCR:
      ├─ Split image into text lines (horizontal projection)
      ├─ Load Model & Processor (first run: ~1-2 GB)
      ├─ Process each line through transformer
      └─ Return concatenated results
  ↓
Display Results
  ↓
Save to Output File
```

### 2. **Web UI Workflow** (`app.py` + `index.html`)

```
Frontend (index.html/script.js)
  ├─ User uploads/drags image
  ├─ Select engine & mode options
  └─ Click "Extract Text"
       ↓
POST /api/extract (image + options)
       ↓
Backend (Flask app.py)
  ├─ Validate file format
  ├─ Save to temp directory
  ├─ Call extract_text() from python.py
  ├─ Return JSON response
  └─ Clean up temp file
       ↓
Frontend displays extracted text
  ├─ Show in result card
  ├─ Allow copy to clipboard
  └─ Option to clear & try another
```

---

## 🔧 Core Components

### `python.py` — OCR Engine

**Key Functions:**

- `extract_text(image_path, mode, line_mode, engine)` — Main extraction function
  - `engine`: "easyocr" or "trocr"
  - `mode`: "printed", "handwritten", or "large" (TrOCR only)
  - `line_mode`: Split image into lines for better accuracy (TrOCR)

- `load_model(mode)` — Lazy loads and caches TrOCR models
- `preprocess_image(img)` — Converts to RGB, resizes if needed
- `split_into_lines(img)` — Detects individual text lines using horizontal projection
- `extract_text_easyocr(image_path)` — EasyOCR extraction
- `run_trocr(processor, model, device, img)` — TrOCR inference

**Model Caching:**
- Models are downloaded once and cached locally
- Subsequent runs use cached models (much faster)

### `app.py` — Flask Backend

**Endpoints:**

- `GET /` — Serves `index.html`
- `GET /style.css` — Serves stylesheet
- `GET /script.js` — Serves frontend script
- `POST /api/extract` — Accepts image upload, returns extracted text
  - Request: multipart form data with image file
  - Response: JSON with extracted text or error message

**Security:**
- Validates file format before processing
- Saves to secure temp directory with UUID-based names
- Cleans up temp files after processing

### `index.html` — Web UI

**Features:**
- Drag-and-drop upload zone
- Image preview
- Engine selection (EasyOCR/TrOCR)
- TrOCR mode selection (visible when TrOCR is selected)
- Loading spinner during processing
- Copy-to-clipboard button
- Error handling with dismissible banners

### `script.js` — Frontend Logic

Handles:
- File upload validation
- Drag-and-drop functionality
- API calls to `/api/extract`
- UI state management (showing/hiding elements)
- Copy to clipboard functionality
- Error display

---

## 📊 Supported Image Formats

- ✅ JPG / JPEG
- ✅ PNG
- ✅ BMP
- ✅ TIFF
- ✅ WEBP

---

## ⚙️ Configuration & Advanced Options

### Image Preprocessing

Images are automatically:
1. Converted to RGB
2. Resized if larger than 2000px (maintains aspect ratio)
3. Split into individual text lines (TrOCR only)

### Model Selection

**TrOCR Models:**

| Mode         | Model                          | Use Case                    |
|--------------|--------------------------------|-----------------------------|
| `printed`    | microsoft/trocr-base-printed   | Typed/printed documents     |
| `handwritten`| microsoft/trocr-base-handwritten | Handwritten notes           |
| `large`      | microsoft/trocr-large-printed  | High-accuracy printed text  |

**EasyOCR:**
- Multilingual support (default: English)
- Auto-detects text direction
- Good for paragraph-level text

---

## 💾 Output

### CLI Output

```
Image  : document.png
Engine : easyocr

============================================================
EXTRACTED TEXT
============================================================
Lorem ipsum dolor sit amet, consectetur adipiscing elit.
Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua.
============================================================

Saved to: document_extracted.txt
```

### Web UI Output

- Displayed in result card
- Copyable to clipboard
- Auto-saved if browser supports download

---

## 🎨 Example Results

**CLI Example:**
```bash
$ python python.py notes.jpg --mode handwritten
Loading model  : microsoft/trocr-base-handwritten
First run downloads ~1-2 GB — cached locally for future use.
Model ready on : CUDA

Processing 5 line(s)…
  [  1/  5] Todo list for project
  [  2/  5] - Implement OCR backend
  [  3/  5] - Build web interface
  [  4/  5] - Test with handwritten notes
  [  5/  5] - Deploy to production

============================================================
EXTRACTED TEXT
============================================================
Todo list for project
- Implement OCR backend
- Build web interface
- Test with handwritten notes
- Deploy to production
============================================================

Saved to: notes_extracted.txt
```

---

## 🔍 Troubleshooting

### Missing Dependencies
```
Error: Missing dependencies. Install with:
  pip install torch torchvision transformers pillow
```
**Solution:** Run the install command shown

### CUDA/GPU Not Detected
Models will fall back to CPU automatically. To use GPU:
- Ensure NVIDIA CUDA toolkit is installed
- Install PyTorch with CUDA support: `pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118`

### First Run is Slow
Models are ~1-2 GB and download on first use. Subsequent runs use cached models and are much faster.

### Poor Text Recognition
- Try different OCR engine or mode
- For handwritten text, use `--mode handwritten`
- For documents, use `--engine easyocr`
- Ensure image is clear and well-lit

### Git Push Fails with 403 (PAT Authentication)
If `git push` returns `remote: Permission to <owner>/<repo>.git denied`:

1. Verify you are pushing to a repository you can write to:
   ```bash
   git remote -v
   ```
2. Use a GitHub Personal Access Token (PAT) with the correct scope:
   - Classic PAT: `repo`
   - Fine-grained PAT: repository access with **Contents: Read and write**
3. Re-authenticate and push again:
   ```bash
   git push -u origin main
   ```
4. If it still fails, confirm:
   - the repository owner granted you write access
   - the PAT is not expired/revoked
   - you are signed into the correct GitHub account

---

## 📝 License

This project uses:
- **EasyOCR** — Apache 2.0
- **TrOCR** (Microsoft) — MIT
- **Flask** — BSD
- **PyTorch** — BSD

---

## 🤝 Contributing

Feel free to:
- Report issues
- Suggest improvements
- Submit pull requests

---

## 📧 Support

For questions or issues, check the project's documentation or create an issue.

---

**Enjoy extracting text from images! 🎉**
