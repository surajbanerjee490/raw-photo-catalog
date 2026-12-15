import shutil
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from backend.database import init_db, get_connection
from backend.scanner import extract_folder_metadata
from backend.processor import process_raw_file

app = FastAPI(title="RAW Photo Catalog & EXIF Organizer")

ROOT_DIR = Path(__file__).resolve().parent.parent
THUMB_DIR = ROOT_DIR / "thumbnails"
FRONTEND_DIR = ROOT_DIR / "frontend"

THUMB_DIR.mkdir(exist_ok=True)
app.mount("/thumbnails", StaticFiles(directory=str(THUMB_DIR)), name="thumbnails")

@app.on_event("startup")
def startup_event():
    init_db()

class ScanRequest(BaseModel):
    folder_path: str

class OrganizeRequest(BaseModel):
    destination_root: str

@app.get("/")
def serve_ui():
    return FileResponse(FRONTEND_DIR / "index.html")

@app.post("/api/scan")
def scan_folder(req: ScanRequest):
    target = Path(req.folder_path)
    if not target.exists() or not target.is_dir():
        raise HTTPException(status_code=400, detail="Invalid folder path.")

    records = extract_folder_metadata(str(target))
    conn = get_connection()
    cursor = conn.cursor()
    added = 0

    for rec in records:
        cursor.execute("SELECT id FROM photos WHERE file_path = ?", (rec["file_path"],))
        if cursor.fetchone():
            continue

        try:
            thumb_path, sharpness, file_hash = process_raw_file(rec["file_path"])
            thumb_url = f"/thumbnails/{Path(thumb_path).name}"
        except Exception:
            thumb_url, sharpness, file_hash = None, 0.0, None

        cursor.execute("""
            INSERT INTO photos (
                file_path, file_name, file_hash, camera_make, camera_model,
                lens_model, iso, aperture, shutter_speed, focal_length,
                date_taken, sharpness_score, thumb_path
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            rec["file_path"], rec["file_name"], file_hash, rec["camera_make"],
            rec["camera_model"], rec["lens_model"], rec["iso"], rec["aperture"],
            rec["shutter_speed"], rec["focal_length"], rec["date_taken"],
            sharpness, thumb_url
        ))
        added += 1

    conn.commit()
    conn.close()
    return {"scanned": len(records), "newly_added": added}

@app.get("/api/photos")
def list_photos(
    camera: Optional[str] = Query(None),
    lens: Optional[str] = Query(None),
    max_iso: Optional[int] = Query(None),
    min_sharpness: Optional[float] = Query(None)
):
    query = "SELECT * FROM photos WHERE 1=1"
    params = []

    if camera:
        query += " AND camera_model LIKE ?"
        params.append(f"%{camera}%")
    if lens:
        query += " AND lens_model LIKE ?"
        params.append(f"%{lens}%")
    if max_iso is not None:
        query += " AND iso <= ?"
        params.append(max_iso)
    if min_sharpness is not None:
        query += " AND sharpness_score >= ?"
        params.append(min_sharpness)

    query += " ORDER BY date_taken DESC"
    conn = get_connection()
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.post("/api/organize")
def organize_files(req: OrganizeRequest):
    dest_root = Path(req.destination_root)
    dest_root.mkdir(parents=True, exist_ok=True)

    conn = get_connection()
    rows = conn.execute("SELECT id, file_path, file_name, camera_model, date_taken FROM photos").fetchall()
    copied = 0

    for row in rows:
        src = Path(row["file_path"])
        if not src.exists():
            continue

        date_str = row["date_taken"] or "Unknown_Date"
        if ":" in date_str and len(date_str) >= 7:
            year, month = date_str[:4], date_str[5:7]
            folder_date = f"{year}/{month}"
        else:
            folder_date = "Unknown_Date"

        cam = (row["camera_model"] or "Unknown_Camera").replace(" ", "_")
        target_dir = dest_root / folder_date / cam
        target_dir.mkdir(parents=True, exist_ok=True)

        target_file = target_dir / row["file_name"]
        if not target_file.exists():
            shutil.copy2(src, target_file)
            copied += 1

    conn.close()
    return {"organized_copies": copied, "destination": str(dest_root)}
