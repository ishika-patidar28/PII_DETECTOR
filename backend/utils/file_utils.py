import os
from pathlib import Path


ALLOWED_EXTENSIONS = {"pdf", "txt", "png", "jpg", "jpeg", "gif", "bmp", "tiff", "webp"}


def save_file(file, upload_folder):
    if not file:
        return None

    Path(upload_folder).mkdir(parents=True, exist_ok=True)
    file_path = Path(upload_folder) / file.filename
    file.save(file_path)
    return str(file_path)


def read_file(file_path):
    with open(file_path, "r", encoding="utf-8", errors="ignore") as handle:
        return handle.read()


def delete_file(file_path):
    if os.path.exists(file_path):
        os.remove(file_path)
        return True
    return False


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
