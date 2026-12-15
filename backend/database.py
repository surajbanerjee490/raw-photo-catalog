import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "catalog.db"

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS photos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_path TEXT UNIQUE NOT NULL,
            file_name TEXT NOT NULL,
            file_hash TEXT,
            camera_make TEXT,
            camera_model TEXT,
            lens_model TEXT,
            iso INTEGER,
            aperture REAL,
            shutter_speed TEXT,
            focal_length REAL,
            date_taken TEXT,
            sharpness_score REAL,
            thumb_path TEXT,
            rating INTEGER DEFAULT 0
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_camera ON photos(camera_model);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_lens ON photos(lens_model);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_iso ON photos(iso);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_date ON photos(date_taken);")
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print(f"Database initialized at {DB_PATH}")
