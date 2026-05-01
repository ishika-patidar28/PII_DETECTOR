import re
from collections import Counter


PII_PATTERNS = (
    {
        "label": "AADHAAR",
        "category": "Government ID",
        "pattern": re.compile(r"(?<!\d)(\d{4}\s?\d{4}\s?\d{4})(?!\d)"),
        "document_types": ["Aadhaar Card"],
        "risk": "high",
        "placeholder": "[AADHAAR_REDACTED]",
    },
    {
        "label": "PAN",
        "category": "Government ID",
        "pattern": re.compile(r"\b([A-Z]{5}[0-9]{4}[A-Z])\b"),
        "document_types": ["PAN Card"],
        "risk": "high",
        "placeholder": "[PAN_REDACTED]",
    },
    {
        "label": "DRIVING_LICENSE",
        "category": "Government ID",
        "pattern": re.compile(r"\b([A-Z]{2}[ -]?\d{2}[ -]?\d{11}|\d{2}-\d{4}-\d{7})\b"),
        "document_types": ["Driving Licence"],
        "risk": "high",
        "placeholder": "[DL_REDACTED]",
    },
    {
        "label": "VOTER_ID",
        "category": "Government ID",
        "pattern": re.compile(r"\b([A-Z]{3}[0-9]{7})\b"),
        "document_types": ["Voter ID"],
        "risk": "high",
        "placeholder": "[VOTER_ID_REDACTED]",
    },
    {
        "label": "PASSPORT",
        "category": "Government ID",
        "pattern": re.compile(r"\b([A-Z][0-9]{7})\b"),
        "document_types": ["Passport"],
        "risk": "high",
        "placeholder": "[PASSPORT_REDACTED]",
    },
    {
        "label": "PHONE",
        "category": "Contact",
        "pattern": re.compile(r"(?:(?<=\s)|^)(\+91[-\s]?\d{10}|[6-9]\d{9})(?=\s|$|[.,;])"),
        "document_types": [],
        "risk": "medium",
        "placeholder": "[PHONE_REDACTED]",
    },
    {
        "label": "EMAIL",
        "category": "Contact",
        "pattern": re.compile(r"\b([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})\b"),
        "document_types": [],
        "risk": "medium",
        "placeholder": "[EMAIL_REDACTED]",
    },
    {
        "label": "PIN_CODE",
        "category": "Location",
        "pattern": re.compile(r"\b([1-9][0-9]{5})\b"),
        "document_types": [],
        "risk": "low",
        "placeholder": "[PIN_REDACTED]",
    },
    {
        "label": "BANK_ACCOUNT",
        "category": "Financial",
        "pattern": re.compile(r"\b(\d{9,18})\b"),
        "document_types": [],
        "risk": "high",
        "placeholder": "[ACCOUNT_REDACTED]",
    },
    {
        "label": "CREDIT_CARD",
        "category": "Financial",
        "pattern": re.compile(r"\b(\d{4}[ -]?\d{4}[ -]?\d{4}[ -]?\d{4})\b"),
        "document_types": [],
        "risk": "high",
        "placeholder": "[CARD_REDACTED]",
    },
)


DOCUMENT_KEYWORDS = {
    "Aadhaar Card": ("aadhaar", "uidai", "government of india"),
    "PAN Card": ("income tax department", "permanent account number", "pan"),
    "Driving Licence": ("driving licence", "driving license", "transport", "dl no"),
    "Voter ID": ("election commission", "elector", "voter id"),
    "Passport": ("passport", "republic of india", "nationality"),
}


def _normalize_value(value):
    return re.sub(r"\s+", " ", value.strip())


def _add_document_signals(text, findings):
    lowered = text.lower()
    document_counter = Counter()

    for document_type, keywords in DOCUMENT_KEYWORDS.items():
        if any(keyword in lowered for keyword in keywords):
            document_counter[document_type] += 1

    for finding in findings:
        for document_type in finding["document_types"]:
            document_counter[document_type] += 2

    return [
        {"document_type": document_type, "confidence": score}
        for document_type, score in document_counter.most_common()
    ]


def detect_pii(text):
    if not text:
        return []

    findings = []
    seen = set()

    for rule in PII_PATTERNS:
        for match in rule["pattern"].finditer(text):
            value = _normalize_value(match.group(1))
            start = match.start(1)
            end = match.end(1)
            key = (rule["label"], match.start(1), match.end(1), value)
            if key in seen:
                continue
            if any(start < item["end"] and end > item["start"] for item in findings):
                continue

            seen.add(key)
            findings.append(
                {
                    "type": rule["label"],
                    "category": rule["category"],
                    "value": value,
                    "start": start,
                    "end": end,
                    "risk": rule["risk"],
                    "document_types": rule["document_types"],
                    "placeholder": rule["placeholder"],
                }
            )

    findings.sort(key=lambda item: (item["start"], item["end"]))
    return findings


def build_analysis(text):
    findings = detect_pii(text)
    document_signals = _add_document_signals(text, findings)
    categories = sorted({finding["category"] for finding in findings})

    return {
        "text": text,
        "findings": findings,
        "summary": {
            "pii_count": len(findings),
            "category_count": len(categories),
            "categories": categories,
            "document_signals": document_signals,
            "needs_review": bool(findings),
        },
    }
