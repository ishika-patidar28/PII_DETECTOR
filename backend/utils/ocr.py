import os
from pathlib import Path

try:
    import fitz
except ImportError:  # pragma: no cover
    fitz = None

try:
    import pytesseract
except ImportError:  # pragma: no cover
    pytesseract = None

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None


TESSERACT_CANDIDATES = (
    os.getenv("TESSERACT_CMD"),
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Users\ASUS\Tesseract-OCR\tesseract.exe",
)


def configure_tesseract():
    if not pytesseract:
        return False

    for candidate in TESSERACT_CANDIDATES:
        if candidate and os.path.exists(candidate):
            pytesseract.pytesseract.tesseract_cmd = candidate
            return True

    return False


def _extract_pdf_text(file_path):
    if not fitz:
        raise RuntimeError("PyMuPDF is required to read PDF files.")

    with fitz.open(file_path) as document:
        pages = [page.get_text("text") for page in document]
    return "\n".join(page for page in pages if page.strip()).strip()


def _extract_image_text(file_path):
    if not (Image and pytesseract):
        raise RuntimeError("Pillow and pytesseract are required for image OCR.")
    if not configure_tesseract():
        raise RuntimeError("Tesseract OCR is not configured on this system.")

    with Image.open(file_path) as image:
        return pytesseract.image_to_string(image).strip()


def extract_text(file_path):
    suffix = Path(file_path).suffix.lower()

    if suffix == ".txt":
        with open(file_path, "r", encoding="utf-8", errors="ignore") as handle:
            return handle.read()

    if suffix == ".pdf":
        return _extract_pdf_text(file_path)

    if suffix in {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tiff", ".webp"}:
        return _extract_image_text(file_path)

    raise ValueError(f"Unsupported file type: {suffix}")
