#!/usr/bin/env python3
"""Draw the catalog icon as a 64 px PNG: a fault trace cutting offset
ground, in two colours of GEM's slip-type palette.

No third-party logo. stac-js rejects SVG icons, hence PNG.

    python3 tools/icon.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "catalog" / "_assets" / "icon.png"
S = 256  # drawn at 4x, saved at 64 px
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
mask = Image.new("L", (S, S), 0)
ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=48, fill=255)
img.paste(Image.new("RGBA", (S, S), "#f1e9d6"), (0, 0), mask)
d = ImageDraw.Draw(img)
# Two blocks of ground, one each side of the fault, with a stream offset
# across it (a dextral offset), and the trace itself in GEM's normal red.
d.line([(20, 70), (118, 108)], fill="#0000ff", width=14)
d.line([(138, 150), (236, 188)], fill="#0000ff", width=14)
d.line([(70, 236), (186, 20)], fill="#e31a1c", width=22)
img.resize((64, 64), Image.LANCZOS).save(OUT)
print(OUT)
