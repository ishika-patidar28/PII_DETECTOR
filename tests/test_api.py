import io

from backend.app import create_app


def test_health_endpoint():
    app = create_app()
    client = app.test_client()

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_text_analysis_endpoint():
    app = create_app()
    client = app.test_client()

    response = client.post("/api/analyze-text", json={"text": "PAN ABCDE1234F"})
    payload = response.get_json()

    assert response.status_code == 200
    assert payload["pii_count"] == 1
    assert payload["findings"][0]["type"] == "PAN"
    assert payload["findings"][0]["masked_value"] != "ABCDE1234F"
    assert "ABCDE1234F" not in payload["safe_preview"]
    assert "[PAN_REDACTED]" in payload["redacted_text"]


def test_file_analysis_with_text_upload():
    app = create_app()
    client = app.test_client()

    response = client.post(
        "/api/detect_pii",
        data={"file": (io.BytesIO(b"Reach me at person@example.com"), "sample.txt")},
        content_type="multipart/form-data",
    )
    payload = response.get_json()

    assert response.status_code == 200
    assert payload["pii_count"] == 1
    assert payload["findings"][0]["type"] == "EMAIL"
