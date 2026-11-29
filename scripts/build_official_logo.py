#!/usr/bin/env python3
"""Derive production web icons and social preview from user's APPROVED image.

Source: assets/wrestlewire-official-logo.svg, which contains the selected
championship belt artwork as a transparent embedded WebP. This script never
draws or substitutes a different logo. No network, paid API or photo library.
"""
from __future__ import annotations

import base64
from io import BytesIO
from pathlib import Path
import re

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets" / "wrestlewire-official-logo.svg"
OUT = ROOT / "assets"
RESAMPLE = Image.Resampling.LANCZOS


def approved_source() -> tuple[Image.Image, bytes, str]:
    text = SOURCE.read_text(encoding="utf-8")
    match = re.search(r'data:image/webp;base64,([a-zA-Z0-9+/=]+)', text)
    if not match:
        raise ValueError("Approved original image not found — refuse to improvise")
    raw = base64.b64decode(match.group(1), validate=True)
    im = Image.open(BytesIO(raw)).convert("RGBA")
    if im.width < 500 or im.height < 350:
        raise ValueError("Approved art is unexpectedly small")
    if im.getchannel("A").getextrema() != (0, 255):
        raise ValueError("Expected selected logo with transparent background")
    return im, raw, match.group(1)


def logo_square(im: Image.Image, size: int) -> Image.Image:
    canvas = Image.new("RGBA", (size, size), "#090A0D")
    draw = ImageDraw.Draw(canvas)
    border = max(2, size // 80)
    inset = max(2, size // 38)
    draw.rounded_rectangle((inset, inset, size - inset - 1, size - inset - 1),
                           radius=size // 7, outline="#E31837", width=border)
    target_width = round(size * 0.925)
    target_height = round(target_width * im.height / im.width)
    original = im.resize((target_width, target_height), RESAMPLE)
    canvas.alpha_composite(original, ((size - target_width) // 2,
                                      (size - target_height) // 2))
    return canvas


def create() -> list[Path]:
    OUT.mkdir(parents=True, exist_ok=True)
    im, webp, b64 = approved_source()
    files = []
    target = OUT / "wrestlewire-logo.webp"
    target.write_bytes(webp)
    files.append(target)
    for size in (48, 192, 512):
        path = OUT / f"wrestlewire-icon-{size}.png"
        logo_square(im, size).save(path, "PNG", optimize=True)
        files.append(path)
    apple = ROOT / "apple-touch-icon.png"
    logo_square(im, 180).save(apple, "PNG", optimize=True)
    files.append(apple)
    ico = ROOT / "favicon.ico"
    logo_square(im, 256).convert("RGBA").save(
        ico, format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)]
    )
    files.append(ico)
    root_svg = ROOT / "favicon.svg"
    root_svg.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">'
        '<rect x="0" y="0" width="512" height="512" rx="80" fill="#090A0D"/>'
        '<rect x="7" y="7" width="498" height="498" rx="80" stroke="#E31837" '
        'stroke-width="10" fill="none"/>'
        '<image x="12" y="81" width="488" height="351" '
        f'href="data:image/webp;base64,{b64}"/></svg>\n',
        encoding="utf-8"
    )
    files.append(root_svg)
    social = Image.new("RGB", (1200, 630), "#090A0D")
    d = ImageDraw.Draw(social)
    d.rectangle((0, 0, 1200, 8), fill="#E31837")
    d.rectangle((0, 622, 1200, 629), fill="#E31837")
    w = 780
    h = int(w * im.height / im.width)
    artwork = im.resize((w, h), RESAMPLE)
    social.paste(artwork, ((1200 - w) // 2, (630 - h) // 2), artwork)
    preview = OUT / "wrestlewire-social.jpg"
    social.save(preview, "JPEG", quality=89, optimize=True, progressive=True)
    files.append(preview)
    for path in files:
        if not path.exists() or path.stat().st_size < 100:
            raise AssertionError("Logo asset not created: " + str(path))
    print("Official selected logo ->", len(files), "new brand assets")
    for path in files:
        print(" ", path.relative_to(ROOT), path.stat().st_size, "bytes")
    return files


if __name__ == "__main__":
    create()
