from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image


COLS = 8
ROWS = 4
CELL = 222
OUT_SIZE = (COLS * CELL, ROWS * CELL)


def remove_green_key(img: Image.Image) -> Image.Image:
    """Remove the flat/near-flat green background from the generated source."""
    img = img.convert("RGBA")
    pixels = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = pixels[x, y]
            is_key = g > 115 and g > r * 1.35 and g > b * 1.35
            if is_key:
                pixels[x, y] = (0, 0, 0, 0)
                continue

            # Despill antialiased edge pixels without eating yellow costume parts.
            if g > r and g > b and g - max(r, b) > 18:
                g2 = max(r, b) + 8
                pixels[x, y] = (r, g2, b, a)
    return img


def validate(sheet: Image.Image) -> None:
    if sheet.size != OUT_SIZE:
        raise RuntimeError(f"unexpected size {sheet.size}; expected {OUT_SIZE}")
    if sheet.mode != "RGBA":
        raise RuntimeError(f"unexpected mode {sheet.mode}; expected RGBA")

    alpha = sheet.getchannel("A")
    if alpha.getpixel((0, 0)) != 0 or alpha.getpixel((sheet.width - 1, sheet.height - 1)) != 0:
        raise RuntimeError("sheet corners are not transparent")

    empty = []
    for idx in range(COLS * ROWS):
        x = (idx % COLS) * CELL
        y = (idx // COLS) * CELL
        bbox = alpha.crop((x, y, x + CELL, y + CELL)).getbbox()
        if bbox is None:
            empty.append(idx)
    if empty:
        raise RuntimeError(f"empty cells: {empty}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path, help="Generated 8x4 Sayo sheet on green chroma-key background")
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "assets" / "char-sayo.png",
    )
    args = parser.parse_args()

    src = Image.open(args.source).convert("RGBA")
    # Normalize the generated source into the runtime grid: 8 x 4, 222px cells.
    resized = src.resize(OUT_SIZE, Image.Resampling.LANCZOS)
    sheet = remove_green_key(resized)
    validate(sheet)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.out)
    print(f"wrote {args.out} {sheet.size}")


if __name__ == "__main__":
    main()
