from pathlib import Path

from flask import Blueprint, jsonify, request, send_from_directory

try:
    from backend.database.db import save_data
    from backend.services.pii_processor import build_analysis
    from backend.services.redaction import create_visual_redaction, mask_data
    from backend.utils.file_utils import allowed_file
    from backend.utils.ocr import extract_text
except ModuleNotFoundError:  # pragma: no cover
    from database.db import save_data
    from services.pii_processor import build_analysis
    from services.redaction import create_visual_redaction, mask_data
    from utils.file_utils import allowed_file
    from utils.ocr import extract_text


api = Blueprint("api", __name__)
UPLOAD_FOLDER = Path(__file__).resolve().parents[1] / "uploads"
REDACTED_FOLDER = UPLOAD_FOLDER / "redacted"


def _mask_value(value):
    compact = value.strip()
    if len(compact) <= 4:
        return "*" * len(compact)

    visible = min(4, max(1, len(compact) // 4))
    return f'{compact[:visible]}{"*" * max(4, len(compact) - (visible * 2))}{compact[-visible:]}'


def _serialize_analysis(text):
    analysis = build_analysis(text)
    redacted_text = mask_data(text, analysis["findings"])
    findings = [
        {
            "type": finding["type"],
            "category": finding["category"],
            "risk": finding["risk"],
            "document_types": finding["document_types"],
            "masked_value": _mask_value(finding["value"]),
        }
        for finding in analysis["findings"]
    ]
    summary = analysis["summary"]

    return {
        "pii_count": summary["pii_count"],
        "category_count": summary["category_count"],
        "categories": summary["categories"],
        "document_signals": summary["document_signals"],
        "findings": findings,
        "pii_results": [
            f'{finding["type"]}: {finding["masked_value"]} ({finding["category"]}, risk {finding["risk"]})'
            for finding in findings
        ],
        "safe_preview": redacted_text,
        "redacted_text": redacted_text,
        "needs_review": summary["needs_review"],
    }


@api.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


@api.route("/api/redacted-files/<path:filename>", methods=["GET"])
def redacted_file(filename):
    return send_from_directory(REDACTED_FOLDER, filename, as_attachment=False)


@api.route("/api/detect", methods=["POST"])
@api.route("/api/analyze-text", methods=["POST"])
def detect_text():
    payload = request.get_json(silent=True) or {}
    text = (payload.get("text") or "").strip()

    if not text:
        return jsonify({"error": "No text provided"}), 400

    return jsonify(_serialize_analysis(text)), 200


@api.route("/api/detect_pii", methods=["POST"])
def detect_file():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400
    if not allowed_file(file.filename):
        return jsonify({"error": "Unsupported file type"}), 400

    UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
    file_path = UPLOAD_FOLDER / file.filename
    file.save(file_path)

    try:
        text = extract_text(str(file_path))
        analysis = build_analysis(text)
        response = _serialize_analysis(text)
        response["filename"] = file.filename
        visual_redaction = create_visual_redaction(str(file_path), analysis["findings"], REDACTED_FOLDER)
        if visual_redaction:
            response["redacted_file_url"] = f"/api/redacted-files/{visual_redaction.name}"
            response["redacted_file_name"] = visual_redaction.name
            response["redacted_file_kind"] = "pdf" if visual_redaction.suffix.lower() == ".pdf" else "image"
        else:
            response["redacted_file_url"] = None
            response["redacted_file_name"] = None
            response["redacted_file_kind"] = None

        save_data(file.filename, analysis["findings"])
        return jsonify(response), 200
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@api.route("/api/redact", methods=["POST"])
def redact():
    payload = request.get_json(silent=True) or {}
    text = payload.get("text", "")
    pii_data = payload.get("pii", [])

    if not text:
        return jsonify({"error": "No text provided"}), 400

    raw_findings = build_analysis(text)["findings"] if pii_data and "start" not in pii_data[0] else pii_data
    return jsonify({"redacted_text": mask_data(text, raw_findings)}), 200
