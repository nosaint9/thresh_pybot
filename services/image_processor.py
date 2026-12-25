import io
import numpy as np
from PIL import Image, ImageOps, ImageEnhance
from rembg import remove


def process_xerox(image_bytes: bytes) -> bytes:
    """Жесткий ч/б порог + пленочное зерно (эффект ксерокса)."""
    img = Image.open(io.BytesIO(image_bytes)).convert("L")
    img = ImageOps.autocontrast(img, cutoff=5)

    arr = np.array(img)
    threshold = 115
    arr = np.where(arr > threshold, 255, 0).astype(np.uint8)
    
    noise = np.random.randint(-45, 45, arr.shape, dtype=np.int16)
    arr = np.clip(arr.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    
    result = Image.fromarray(arr, mode="L").convert("RGB")
    return _to_bytes(result)


def process_red_silhouette(image_bytes: bytes) -> bytes:
    """Вырезает объект через нейросеть rembg и ставит на кислотно-красный фон."""
    cutout_bytes = remove(image_bytes)
    fg = Image.open(io.BytesIO(cutout_bytes)).convert("RGBA")
    
    r, g, b, alpha = fg.split()
    gray = ImageOps.grayscale(fg.convert("RGB"))
    gray = ImageEnhance.Contrast(gray).enhance(2.2)
    fg_dark = Image.merge("RGBA", (gray, gray, gray, alpha))

    bg = Image.new("RGBA", fg.size, (165, 0, 15, 255))
    combined = Image.alpha_composite(bg, fg_dark).convert("RGB")
    return _to_bytes(combined)


def process_glitch(image_bytes: bytes) -> bytes:
    """Хроматическая аберрация (сдвиг RGB каналов) + сканлайны."""
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    arr = np.array(img)
    
    shift = max(10, img.width // 45)

    r = np.roll(arr[:, :, 0], shift, axis=1)
    g = arr[:, :, 1]
    b = np.roll(arr[:, :, 2], -shift, axis=1)
    
    glitched = np.stack([r, g, b], axis=2)

    glitched[::4, :, :] = (glitched[::4, :, :] * 0.4).astype(np.uint8)
    
    result = Image.fromarray(glitched)
    return _to_bytes(result)


def _to_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    return buf.getvalue()
