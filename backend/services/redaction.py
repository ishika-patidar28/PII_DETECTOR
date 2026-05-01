import re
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
    from PIL import Image, ImageDraw
except ImportError:  # pragma: no cover
    Image = None
    ImageDraw = None

try:
    from backend.utils.ocr import configure_tesseract
except ModuleNotFoundError:  # pragma: no cover
    from utils.ocr import configure_tesseract


IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tiff", ".webp"}


def mask_data(text, pii_data):
    if not text or not pii_data:
        return text

    redacted_parts = []
    cursor = 0

    for finding in sorted(pii_data, key=lambda item: item["start"]):
        start = finding["start"]
        end = finding["end"]

        if start < cursor:
            continue

        redacted_parts.append(text[cursor:start])
        redacted_parts.append(finding.get("placeholder", "[REDACTED]"))
        cursor = end

    redacted_parts.append(text[cursor:])
    return "".join(redacted_parts)


def _normalize_token(value):
    return re.sub(r"[^a-z0-9@._+-]", "", value.lower())


def _tokens_from_value(value):
    parts = re.split(r"\s+", value.strip())
    return [_normalize_token(part) for part in parts if _normalize_token(part)]


def _collect_ocr_words(image):
    if not pytesseract:
        raise RuntimeError("pytesseract is required for visual redaction.")
    if not configure_tesseract():
        raise RuntimeError("Tesseract OCR is not configured on this system.")

    data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
    words = []

    for index, raw_text in enumerate(data["text"]):
        token = _normalize_token(raw_text)
        if not token:
            continue

        left = int(data["left"][index])
        top = int(data["top"][index])
        width = int(data["width"][index])
        height = int(data["height"][index])

        words.append(
            {
                "token": token,
                "box": (left, top, left + width, top + height),
            }
        )

    return words


def _find_boxes_for_value(words, value):
    tokens = _tokens_from_value(value)
    if not tokens:
        return []

    matches = []
    for start in range(0, len(words) - len(tokens) + 1):
        candidate = [word["token"] for word in words[start : start + len(tokens)]]
        if candidate != tokens:
            continue

        boxes = [word["box"] for word in words[start : start + len(tokens)]]
        left = min(box[0] for box in boxes)
        top = min(box[1] for box in boxes)
        right = max(box[2] for box in boxes)
        bottom = max(box[3] for box in boxes)
        matches.append((left, top, right, bottom))

    return matches


def redact_image_file(file_path, findings, output_dir):
    if not Image or not ImageDraw:
        raise RuntimeError("Pillow is required for image redaction.")

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    source_path = Path(file_path)
    destination = output_dir / f"{source_path.stem}_redacted.png"

    with Image.open(source_path) as image:
        working_image = image.convert("RGB")
        words = _collect_ocr_words(working_image)
        draw = ImageDraw.Draw(working_image)

        for finding in findings:
            for box in _find_boxes_for_value(words, finding["value"]):
                draw.rectangle(box, fill="black")

        working_image.save(destination, format="PNG")

    return destination


def redact_pdf_file(file_path, findings, output_dir):
    if not fitz:
        raise RuntimeError("PyMuPDF is required for PDF redaction.")

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    source_path = Path(file_path)
    destination = output_dir / f"{source_path.stem}_redacted.pdf"

    document = fitz.open(source_path)
    try:
        for page in document:
            for finding in findings:
                for rect in page.search_for(finding["value"]):
                    page.add_redact_annot(rect, fill=(0, 0, 0))
            page.apply_redactions()

        document.save(destination)
    finally:
        document.close()

    return destination


def create_visual_redaction(file_path, findings, output_dir):
    suffix = Path(file_path).suffix.lower()
    if not findings:
        return None

    if suffix in IMAGE_SUFFIXES:
        return redact_image_file(file_path, findings, output_dir)

    if suffix == ".pdf":
        return redact_pdf_file(file_path, findings, output_dir)

    return None
