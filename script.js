// ── DOM references ────────────────────────────────────────────────────────────
const dropZone       = document.getElementById("dropZone");
const fileInput      = document.getElementById("fileInput");
const previewWrapper = document.getElementById("previewWrapper");
const previewImg     = document.getElementById("previewImg");
const clearBtn       = document.getElementById("clearBtn");
const engineSelect   = document.getElementById("engineSelect");
const modeGroup      = document.getElementById("modeGroup");
const modeSelect     = document.getElementById("modeSelect");
const extractBtn     = document.getElementById("extractBtn");
const btnText        = extractBtn.querySelector(".btn-text");
const spinner        = document.getElementById("spinner");
const resultCard     = document.getElementById("resultCard");
const resultText     = document.getElementById("resultText");
const copyBtn        = document.getElementById("copyBtn");
const errorBanner    = document.getElementById("errorBanner");
const errorMsg       = document.getElementById("errorMsg");
const dismissError   = document.getElementById("dismissError");

let selectedFile = null;

// ── File selection ───────────────────────────────────────────────────────────
function handleFile(file) {
  if (!file) return;
  selectedFile = file;

  const reader = new FileReader();
  reader.onload = (e) => {
    previewImg.src = e.target.result;
    previewWrapper.classList.remove("hidden");
    dropZone.classList.add("hidden");
    extractBtn.disabled = false;
    hideError();
    resultCard.classList.add("hidden");
  };
  reader.readAsDataURL(file);
}

fileInput.addEventListener("change", () => handleFile(fileInput.files[0]));

clearBtn.addEventListener("click", () => {
  selectedFile = null;
  fileInput.value = "";
  previewWrapper.classList.add("hidden");
  dropZone.classList.remove("hidden");
  extractBtn.disabled = true;
});

// ── Drag & Drop ──────────────────────────────────────────────────────────────
dropZone.addEventListener("click", () => fileInput.click());

dropZone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropZone.classList.add("drag-over");
});

dropZone.addEventListener("dragleave", () => {
  dropZone.classList.remove("drag-over");
});

dropZone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropZone.classList.remove("drag-over");
  const file = e.dataTransfer.files[0];
  if (file) handleFile(file);
});

// ── Engine toggle ────────────────────────────────────────────────────────────
engineSelect.addEventListener("change", () => {
  modeGroup.classList.toggle("hidden", engineSelect.value !== "trocr");
});

// ── Extract ──────────────────────────────────────────────────────────────────
extractBtn.addEventListener("click", async () => {
  if (!selectedFile) return;

  // UI: loading state
  extractBtn.disabled = true;
  btnText.textContent = "Extracting…";
  spinner.classList.remove("hidden");
  resultCard.classList.add("hidden");
  hideError();

  const formData = new FormData();
  formData.append("image", selectedFile);
  formData.append("engine", engineSelect.value);
  formData.append("mode", modeSelect.value);

  try {
    const res = await fetch("/api/extract", { method: "POST", body: formData });
    const data = await res.json();

    if (!res.ok) {
      showError(data.error || "Something went wrong.");
      return;
    }

    resultText.textContent = data.text;
    resultCard.classList.remove("hidden");
  } catch (err) {
    showError("Could not reach the server. Is app.py running?");
  } finally {
    extractBtn.disabled = false;
    btnText.textContent = "Extract Text";
    spinner.classList.add("hidden");
  }
});

// ── Copy ─────────────────────────────────────────────────────────────────────
copyBtn.addEventListener("click", () => {
  navigator.clipboard.writeText(resultText.textContent).then(() => {
    copyBtn.textContent = "✓ Copied!";
    setTimeout(() => (copyBtn.innerHTML = "&#128203; Copy"), 1500);
  });
});

// ── Error helpers ────────────────────────────────────────────────────────────
function showError(msg) {
  errorMsg.textContent = msg;
  errorBanner.classList.remove("hidden");
}

function hideError() {
  errorBanner.classList.add("hidden");
}

dismissError.addEventListener("click", hideError);
