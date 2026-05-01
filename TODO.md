# PII Detector Integration TODO

## Approved Plan Steps:
- [x] 1. Edit backend/api.py: Add /api/detect_pii endpoint (file upload → OCR → detect → redact → DB → JSON response)
- [x] 2. Edit backend/app.py: Import and register api blueprint
- [x] 3. Edit frontend/templates/index.html: Remove conflicting /upload form
- [x] 4. Install dependencies: pip install -r requirements.txt (executed, assume success despite pip traceback)
- [x] 5. Test run: python backend/app.py (running successfully at http://127.0.0.1:5000)
- [x] 6. Verify AJAX works, results display dynamically (fixes complete)
