"""Build high-fidelity, smaller responsive copies of the OSR homepage hero.
Original 1800px image remains unchanged; image generation fails closed on poor quality.
"""
from __future__ import annotations

import io
import json
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "assets/photos/geumgang-sejonbong.webp"
SIZES = (960, 1280)
QUALITY_LEVELS = (82, 84, 86, 88, 90, 92, 94, 96)
MIN_PSNR_DB = 38.0

with Image.open(SOURCE) as img:
    original = img.convert("RGB")
    original_width, original_height = original.size
assert original_width == 1800 and original_height == 600, (
    f"Unexpected hero source dimensions: {original_width}x{original_height}"
)
original_bytes = SOURCE.stat().st_size
measurements = []

for width in SIZES:
    height = round(original_height * width / original_width)
    reference = original.resize((width, height), Image.Resampling.LANCZOS)
    selected = None
    for quality in QUALITY_LEVELS:
        output = io.BytesIO()
        reference.save(output, format="WEBP", quality=quality, method=6)
        payload = output.getvalue()
        with Image.open(io.BytesIO(payload)) as decoded:
            if decoded.size != (width, height):
                raise RuntimeError(f"Incorrect decoded dimensions for {width}px")
            difference = ImageChops.difference(reference, decoded.convert("RGB"))
            rms_channels = ImageStat.Stat(difference).rms
            rms = math.sqrt(sum(value * value for value in rms_channels) / 3)
            psnr = 20 * math.log10(255 / max(rms, 0.0000001))
        if psnr >= MIN_PSNR_DB:
            selected = (quality, payload, psnr)
            break
    if not selected:
        raise RuntimeError(f"No acceptable visually faithful output for width {width}")
    quality, payload, psnr = selected
    if len(payload) >= original_bytes * 0.90:
        raise RuntimeError(f"Responsive {width}px copy provides insufficient byte savings")
    target = SOURCE.with_name(f"geumgang-sejonbong-{width}.webp")
    target.write_bytes(payload)
    measurements.append({
        "file": target.name,
        "dimensions": f"{width}x{height}",
        "bytes": len(payload),
        "source_bytes": original_bytes,
        "saved_percent": round((1 - len(payload) / original_bytes) * 100, 1),
        "quality": quality,
        "psnr_db": round(psnr, 2),
    })

print(json.dumps({"source_dimensions": f"{original_width}x{original_height}", "images": measurements}, ensure_ascii=False, indent=2))
