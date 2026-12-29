import io
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageOps, ImageEnhance, ImageDraw, ImageFilter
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

def _finalize(img: Image.Image, is_pro: bool) -> bytes:
    if not is_pro:
        img = _apply_watermark(img)
    return _to_bytes(img, is_pro=is_pro)

def process_xerox(image_bytes: bytes, is_pro: bool = False) -> bytes:
    img = Image.open(io.BytesIO(image_bytes)).convert("L")
    img = ImageOps.autocontrast(img, cutoff=5)
    
    arr = np.array(img)
    threshold = 115
    arr = np.where(arr > threshold, 255, 0).astype(np.uint8)
    
    noise = np.random.randint(-45, 45, arr.shape, dtype=np.int16)
    arr = np.clip(arr.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    
    result = Image.fromarray(arr, mode="L").convert("RGB")
    return _finalize(result, is_pro)

def process_silhouette(image_bytes: bytes, hex_color: str = "A5000F", is_pro: bool = False) -> bytes:
    cutout_bytes = remove(image_bytes)
    fg = Image.open(io.BytesIO(cutout_bytes)).convert("RGBA")
    
    r, g, b, alpha = fg.split()
    gray = ImageOps.grayscale(fg.convert("RGB"))
    gray = ImageEnhance.Contrast(gray).enhance(2.2)
    fg_dark = Image.merge("RGBA", (gray, gray, gray, alpha))
    
    bg_color = hex_to_rgba(hex_color)
    bg = Image.new("RGBA", fg.size, bg_color)
    combined = Image.alpha_composite(bg, fg_dark).convert("RGB")
    return _finalize(combined, is_pro)

def process_glitch(image_bytes: bytes, is_pro: bool = False) -> bytes:
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    arr = np.array(img)
    
    shift = max(10, img.width // 45)
    r = np.roll(arr[:, :, 0], shift, axis=1)
    g = arr[:, :, 1]
    b = np.roll(arr[:, :, 2], -shift, axis=1)
    
    glitched = np.stack([r, g, b], axis=2)
    glitched[::4, :, :] = (glitched[::4, :, :] * 0.4).astype(np.uint8)
    
    result = Image.fromarray(glitched)
    return _finalize(result, is_pro)

def process_thermal(image_bytes: bytes, is_pro: bool = False) -> bytes:
    img = Image.open(io.BytesIO(image_bytes)).convert("L")
    img = ImageOps.autocontrast(img, cutoff=3)
    arr = np.array(img)
    
    blurred = cv2.GaussianBlur(arr, (7, 7), 0)
    thermal_bgr = cv2.applyColorMap(blurred, cv2.COLORMAP_JET)
    thermal_rgb = cv2.cvtColor(thermal_bgr, cv2.COLOR_BGR2RGB)
    
    noise = np.random.randint(-20, 20, thermal_rgb.shape, dtype=np.int16)
    thermal_rgb = np.clip(thermal_rgb.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    
    result = Image.fromarray(thermal_rgb)
    return _finalize(result, is_pro)

def process_pixel_sort(image_bytes: bytes, is_pro: bool = False) -> bytes:
    cutout_bytes = remove(image_bytes)
    fg = Image.open(io.BytesIO(cutout_bytes)).convert("RGBA")

    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    img = ImageOps.posterize(img, bits=4)
    img = ImageEnhance.Contrast(img).enhance(1.45)
    arr = np.array(img)
    h, w, _ = arr.shape

    gray = np.mean(arr, axis=2).astype(np.float32)
    smooth_gray = cv2.GaussianBlur(gray, (3, 3), 0)

    low_thresh = np.percentile(smooth_gray, 10)
    high_thresh = np.percentile(smooth_gray, 97)
    mask = (smooth_gray > low_thresh) & (smooth_gray < high_thresh)

    sorted_arr = arr.copy()

    for col in range(w):
        col_mask = mask[:, col]
        if not np.any(col_mask):
            continue
        padded = np.concatenate(([False], col_mask, [False]))
        diffs = np.diff(padded.astype(int))
        starts = np.where(diffs == 1)[0]
        ends = np.where(diffs == -1)[0]
        for s, e in zip(starts, ends):
            if e - s > 4:
                segment = sorted_arr[s:e, col]
                brightness = gray[s:e, col]
                order = np.argsort(brightness)
                sorted_arr[s:e, col] = segment[order]

    bg_sorted = Image.fromarray(sorted_arr)
    bg_sorted = bg_sorted.filter(ImageFilter.UnsharpMask(radius=2.0, percent=180, threshold=2))
    combined = Image.alpha_composite(bg_sorted.convert("RGBA"), fg).convert("RGB")
    return _finalize(combined, is_pro)


def process_chrome(image_bytes: bytes, is_pro: bool = False) -> bytes:
    cutout_bytes = remove(image_bytes)
    fg = Image.open(io.BytesIO(cutout_bytes)).convert("RGBA")
    r, g, b, alpha = fg.split()
    
    gray = ImageOps.grayscale(fg.convert("RGB"))
    gray = gray.filter(ImageFilter.GaussianBlur(radius=1.5))
    solarized = ImageOps.solarize(gray, threshold=128)
    solarized = ImageOps.autocontrast(solarized, cutoff=2)
    
    arr = np.array(solarized, dtype=np.float32) / 255.0
    metallic = (np.sin(arr * np.pi * 3.0) * 0.5 + 0.5) * 255.0
    metallic = np.clip(metallic, 0, 255).astype(np.uint8)
    
    chrome_rgb = Image.fromarray(metallic, mode="L").convert("RGB")
    chrome_tint = ImageEnhance.Color(chrome_rgb).enhance(0.0)
    chrome_contrast = ImageEnhance.Contrast(chrome_tint).enhance(1.8)
    
    cr, cg, cb = chrome_contrast.split()
    cb = cb.point(lambda p: min(255, int(p * 1.12)))
    chrome_fg = Image.merge("RGBA", (cr, cg, cb, alpha))
    
    bg = Image.new("RGBA", fg.size, (12, 12, 16, 255))
    combined = Image.alpha_composite(bg, chrome_fg).convert("RGB")
    return _finalize(combined, is_pro)

def process_vhs(image_bytes: bytes, is_pro: bool = False) -> bytes:
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    w, h = img.size

    img = img.filter(ImageFilter.UnsharpMask(radius=1.2, percent=110, threshold=3))

    arr = np.array(img)
    yuv = cv2.cvtColor(arr, cv2.COLOR_RGB2YUV)
    y, u, v = cv2.split(yuv)

    kernel_w = max(13, (w // 45) | 1)
    u = cv2.GaussianBlur(u, (kernel_w, 3), 0)
    v = cv2.GaussianBlur(v, (kernel_w, 3), 0)
    u = np.roll(u, max(2, w // 220), axis=1)
    v = np.roll(v, -max(2, w // 220), axis=1)

    vhs_arr = cv2.cvtColor(cv2.merge([y, u, v]), cv2.COLOR_YUV2RGB).astype(np.float32)

    vhs_arr = vhs_arr * 0.92 + 10.0

    for row in range(0, h, 4):
        if np.random.rand() < 0.35:
            jitter = np.random.choice([-1, 1])
            vhs_arr[row] = np.roll(vhs_arr[row], jitter, axis=0)

    band_y = np.random.randint(int(h * 0.15), int(h * 0.85))
    band_h = max(3, h // 120)
    band_end = min(h, band_y + band_h)
    vhs_arr[band_y:band_end] = np.roll(vhs_arr[band_y:band_end], max(6, w // 55), axis=1)
    snow = np.random.choice([0.0, 150.0], size=(band_end - band_y, w, 1), p=[0.8, 0.2])
    vhs_arr[band_y:band_end] = np.clip(vhs_arr[band_y:band_end] + snow, 0, 255)

    coarse_h = max(1, h // 2)
    coarse_w = max(1, w // 2)
    grain_small = np.random.normal(0, 13, (coarse_h, coarse_w, 1)).astype(np.float32)
    grain = cv2.resize(grain_small, (w, h), interpolation=cv2.INTER_NEAREST)
    grain = np.repeat(grain[:, :, None], 3, axis=2)

    fine_grain = np.random.normal(0, 7, (h, w, 3)).astype(np.float32)
    vhs_arr = vhs_arr + grain + fine_grain

    vhs_arr[::3, :, :] *= 0.90
    vhs_arr = np.clip(vhs_arr, 0, 255).astype(np.uint8)

    result = Image.fromarray(vhs_arr)

    scale = max(2, w // 320)
    osd_w = max(1, w // scale)
    osd_h = max(1, h // scale)
    osd_layer = Image.new("RGBA", (osd_w, osd_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(osd_layer)
    mx = max(8, osd_w // 22)
    my = max(8, osd_h // 22)
    draw.text((mx + 1, my + 1), "PLAY >", fill=(0, 0, 0, 200))
    draw.text((mx, my), "PLAY >", fill=(240, 240, 240, 235))
    draw.text((mx + 1, osd_h - my - 11), "SP 0:00:14  DEC 98", fill=(0, 0, 0, 200))
    draw.text((mx, osd_h - my - 12), "SP 0:00:14  DEC 98", fill=(240, 240, 240, 235))

    osd_scaled = osd_layer.resize((w, h), Image.Resampling.NEAREST)
    result = Image.alpha_composite(result.convert("RGBA"), osd_scaled).convert("RGB")

    return _finalize(result, is_pro)

def _to_bytes(img: Image.Image, is_pro: bool = False) -> bytes:
    buf = io.BytesIO()
    if is_pro:
        img.save(buf, format="PNG")
    else:
        img.save(buf, format="JPEG", quality=92)
    return buf.getvalue()
