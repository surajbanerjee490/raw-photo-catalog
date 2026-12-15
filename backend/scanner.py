import subprocess
import json
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
EXIFTOOL_BIN = ROOT_DIR / "bin" / "exiftool.exe"
RAW_EXTENSIONS = {".cr3", ".cr2", ".nef", ".arw", ".dng", ".raf"}

def extract_folder_metadata(folder_path: str) -> list[dict]:
    cmd = [
        str(EXIFTOOL_BIN),
        "-json",
        "-n",
        "-r",
        "-Make",
        "-Model",
        "-LensModel",
        "-ISO",
        "-FNumber",
        "-ExposureTime",
        "-FocalLength",
        "-DateTimeOriginal",
        folder_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    raw_records = json.loads(result.stdout)

    cleaned = []
    for item in raw_records:
        source = Path(item.get("SourceFile", ""))
        if source.suffix.lower() not in RAW_EXTENSIONS:
            continue

        exp = item.get("ExposureTime")
        if isinstance(exp, (int, float)) and 0 < exp < 1:
            shutter = f"1/{round(1 / exp)}"
        elif exp is not None:
            shutter = str(exp)
        else:
            shutter = None

        cleaned.append({
            "file_path": str(source.resolve()),
            "file_name": source.name,
            "camera_make": item.get("Make"),
            "camera_model": item.get("Model"),
            "lens_model": item.get("LensModel"),
            "iso": item.get("ISO"),
            "aperture": item.get("FNumber"),
            "shutter_speed": shutter,
            "focal_length": item.get("FocalLength"),
            "date_taken": item.get("DateTimeOriginal"),
        })
    return cleaned
