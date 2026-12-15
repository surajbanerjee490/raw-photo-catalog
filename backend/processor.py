import rawpy
import cv2
import hashlib
import numpy as np
from pathlib import Path

THUMB_DIR = Path(__file__).resolve().parent.parent / "thumbnails"
THUMB_DIR.mkdir(exist_ok=True)

def process_raw_file(file_path: str) -> tuple[str, float, str]:
    path = Path(file_path)
    file_hash = hashlib.md5(str(path).encode()).hexdigest()
    thumb_file = THUMB_DIR / f"{file_hash}.jpg"

    with rawpy.imread(str(path)) as raw:
        try:
            thumb = raw.extract_thumb()
            if thumb.format == rawpy.ThumbFormat.JPEG:
                img_array = np.frombuffer(thumb.data, dtype=np.uint8)
                bgr_img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
            else:
                rgb = raw.postprocess(use_camera_wb=True, half_size=True)
                bgr_img = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        except Exception:
            rgb = raw.postprocess(use_camera_wb=True, half_size=True)
            bgr_img = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)

    h, w = bgr_img.shape[:2]
    scale = 800 / max(w, h)
    resized = cv2.resize(bgr_img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(thumb_file), resized, [int(cv2.IMWRITE_JPEG_QUALITY), 85])

    gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
    sharpness = round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 2)

    return str(thumb_file), sharpness, file_hash
