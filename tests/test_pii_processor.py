from backend.services.pii_processor import build_analysis, detect_pii
from backend.services.redaction import mask_data


def test_detects_core_indian_pii():
    text = (
        "Aadhaar 1234 5678 9012, PAN ABCDE1234F, "
        "phone 9876543210, email person@example.com."
    )

    findings = detect_pii(text)
    detected_types = {item["type"] for item in findings}

    assert {"AADHAAR", "PAN", "PHONE", "EMAIL"}.issubset(detected_types)


def test_build_analysis_adds_document_signal():
    text = "Government of India Aadhaar 1234 5678 9012"

    analysis = build_analysis(text)

    assert analysis["summary"]["pii_count"] >= 1
    assert analysis["summary"]["document_signals"][0]["document_type"] == "Aadhaar Card"


def test_redaction_uses_placeholders():
    text = "PAN ABCDE1234F belongs to the applicant."
    redacted = mask_data(text, detect_pii(text))

    assert "ABCDE1234F" not in redacted
    assert "[PAN_REDACTED]" in redacted
