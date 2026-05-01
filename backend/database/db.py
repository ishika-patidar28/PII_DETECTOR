import json
import sqlite3
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent / "db.sqlite3"


def save_data(filename, pii):
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            "CREATE TABLE IF NOT EXISTS logs (id INTEGER PRIMARY KEY AUTOINCREMENT, file TEXT, data TEXT)"
        )
        cur.execute("INSERT INTO logs (file, data) VALUES (?, ?)", (filename, json.dumps(pii)))
        conn.commit()
