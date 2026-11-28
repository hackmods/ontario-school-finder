"""Shrink freshly drawn share pictures: 32-colour palette PNGs (about 15 KB instead of 55 KB each).

    python scripts/shrink_cards.py <file with one PNG path per line>

Called by scripts/share-cards.mjs for the cards it has just drawn. The cards are flat colour and text, so a small
palette with no dithering looks the same; with about 6,500 cards it is the difference between a 100 MB and a
340 MB upload. Each file is replaced in place only after the smaller version has been written."""
import sys
from pathlib import Path

from PIL import Image

COLOURS = 32


def main(list_file: str) -> int:
    paths = [Path(p) for p in Path(list_file).read_text(encoding="utf-8").splitlines() if p.strip()]
    for p in paths:
        with Image.open(p) as im:
            small = im.convert("RGB").quantize(colors=COLOURS, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        tmp = p.with_suffix(".tmp")
        small.save(tmp, "PNG", optimize=True)
        tmp.replace(p)
    print(f"shrank {len(paths)} pictures to {COLOURS} colours")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
