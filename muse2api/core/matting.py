"""Background removal (matting) using rembg with Pillow alpha fallback."""

from __future__ import annotations

import io

from PIL import Image


def remove_background(image_bytes: bytes) -> bytes:
    """Remove background from an image, returning PNG bytes with transparency."""
    try:
        from rembg import remove  # type: ignore[import-not-found]

        out = remove(image_bytes)
        if isinstance(out, bytes) and len(out) > 16:
            return out
    except Exception:
        pass

    # Clean Pillow fallback: convert near-white/uniform border pixels to transparent
    img = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
    pixels = img.load()
    w, h = img.size
    if pixels is not None:
        corner = pixels[0, 0]
        bg_r, bg_g, bg_b = corner[0], corner[1], corner[2]
        for y in range(h):
            for x in range(w):
                r, g, b, a = pixels[x, y]
                if abs(r - bg_r) < 18 and abs(g - bg_g) < 18 and abs(b - bg_b) < 18:
                    pixels[x, y] = (r, g, b, 0)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
