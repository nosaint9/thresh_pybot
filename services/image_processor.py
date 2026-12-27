import io
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageOps, ImageEnhance
from rembg import remove

WATERMARK_PATH = Path(__file__).resolve().parent.parent / "warning.png"

def hex_to_rgba(hex_color: str) -> tuple[int, int, int, int]:
    hex_color = hex_color.lstrip("#")
    r = int(hex_color[0:2], 16)
    g = int(hex_color[2:4], 16)
    b = int(hex_color[4:6], 16)
    return (r, g, b, 255)

def _apply_watermark(img: Image.Image) -> Image.Image:
    if not WATERMARK_PATH.exists():
        return img

    base = img.convert("RGBA")
    wm = Image.open(WATERMARK_PATH).convert("RGBA")
    
    bbox = wm.getbbox()
    if bbox:
        wm = wm.crop(bbox)

    target_width = max(120, int(base.width * 0.30))
    aspect_ratio = wm.height / wm.width
    target_height = int(target_width * aspect_ratio)
    wm_resized = wm.resize((target_width, target_height), Image.Resampling.LANCZOS)

    margin = max(6, int(base.width * 0.015))
    pos_x = base.width - target_width - margin
    pos_y = base.height - target_height - margin

    base.alpha_composite(wm_resized, dest=(pos_x, pos_y))
    return base.convert("RGB")

def process_xerox(image_bytes: bytes) -> bytes:
    img = Image.open(io.BytesIO(image_bytes)).convert("L")
    img = ImageOps.autocontrast(img, cutoff=5)
    
    arr = np.array(img)
    threshold = 115
    arr = np.where(arr > threshold, 255, 0).astype(np.uint8)
    
    noise = np.random.randint(-45, 45, arr.shape, dtype=np.int16)
    arr = np.clip(arr.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    
    result = Image.fromarray(arr, mode="L").convert("RGB")
    result = _apply_watermark(result)
    return _to_bytes(result)

def process_silhouette(image_bytes: bytes, hex_color: str = "A5000F") -> bytes:
    cutout_bytes = remove(image_bytes)
    fg = Image.open(io.BytesIO(cutout_bytes)).convert("RGBA")
    
    r, g, b, alpha = fg.split()
    gray = ImageOps.grayscale(fg.convert("RGB"))
    gray = ImageEnhance.Contrast(gray).enhance(2.2)
    fg_dark = Image.merge("RGBA", (gray, gray, gray, alpha))
    
    bg_color = hex_to_rgba(hex_color)
    bg = Image.new("RGBA", fg.size, bg_color)
    combined = Image.alpha_composite(bg, fg_dark).convert("RGB")
    combined = _apply_watermark(combined)
    return _to_bytes(combined)

def process_glitch(image_bytes: bytes) -> bytes:
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    arr = np.array(img)
    
    shift = max(10, img.width // 45)
    r = np.roll(arr[:, :, 0], shift, axis=1)
    g = arr[:, :, 1]
    b = np.roll(arr[:, :, 2], -shift, axis=1)
    
    glitched = np.stack([r, g, b], axis=2)
    glitched[::4, :, :] = (glitched[::4, :, :] * 0.4).astype(np.uint8)
    
    result = Image.fromarray(glitched)
    result = _apply_watermark(result)
    return _to_bytes(result)

def process_thermal(image_bytes: bytes) -> bytes:
    img = Image.open(io.BytesIO(image_bytes)).convert("L")
    img = ImageOps.autocontrast(img, cutoff=3)
    arr = np.array(img)
    
    blurred = cv2.GaussianBlur(arr, (7, 7), 0)
    thermal_bgr = cv2.applyColorMap(blurred, cv2.COLORMAP_JET)
    thermal_rgb = cv2.cvtColor(thermal_bgr, cv2.COLOR_BGR2RGB)
    
    noise = np.random.randint(-20, 20, thermal_rgb.shape, dtype=np.int16)
    thermal_rgb = np.clip(thermal_rgb.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    
    result = Image.fromarray(thermal_rgb)
    result = _apply_watermark(result)
    return _to_bytes(result)

def _to_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    return buf.getvalue()
