# RAW Photo Catalog & EXIF Organizer

A non-destructive, local-first Digital Asset Management (DAM) web application built with Python, FastAPI, SQLite, ExifTool, rawpy, and OpenCV for cataloging and organizing camera RAW files (.CR3, .CR2, .NEF, .ARW, .DNG).

## Setup on Windows
1. Run: python -m venv venv
2. Activate: .\venv\Scripts\Activate.ps1
3. Install: pip install -r requirements.txt
4. Place exiftool.exe inside bin/exiftool.exe
5. Start server: uvicorn backend.main:app --reload
6. Open http://127.0.0.1:8000
