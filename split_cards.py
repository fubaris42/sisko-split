"""Split SISKOPATUH card-sheet PDFs into one image per person.

These are born-digital PDFs: each card is a placed BACKGROUND IMAGE object with
an exact bounding box, plus a photo, logos and a text layer (name + passport).
So we anchor on the PDF's own coordinates — the background image's bounds ARE
the card rectangle — instead of rendering + image heuristics. That means:

  * exact card bounds (no template matching, no gutter trimming)
  * empty slots and blank card-backs have no background image -> skipped for free
  * dependencies stay tiny: pypdfium2 + pillow (no OpenCV / numpy)

If SISKOPATUH restyles the card, nothing here changes as long as the background
is still a placed image (the anchor is its placement, not its colours).

Each crop is saved as:  <out>/<pdf-stem>/<NNN>_<NAME>_<PASSPORT>.png

CLI:  uv run python split_cards.py <file.pdf | folder> [-o out_dir] [--scale 3]
"""
from __future__ import annotations

import re
import sys
import argparse
from pathlib import Path

import pypdfium2 as pdfium

NAME_RE = re.compile(
    r"([A-Z][A-Z0-9 .,'/()\-]{2,})\s*\n\s*PASSPORT\s*:\s*([A-Za-z0-9]+)")


def _card_rects(page, pw):
    """Bounding boxes (PDF pts, bottom-left origin) of the card background images
    — the largest image objects — in reading order (top-to-bottom, left-to-right)."""
    rects = []
    for obj in page.get_objects():
        if obj.type != pdfium.raw.FPDF_PAGEOBJ_IMAGE:
            continue
        l, b, r, t = obj.get_bounds()
        if (r - l) > 0.2 * pw:                 # a card background, not a photo/logo
            rects.append((l, b, r, t))
    rects.sort(key=lambda z: (-round(z[3]), z[0]))   # high T first, then left x
    return rects


def _people(page):
    """(name, passport, cx, cy) per card, from the text layer, in PDF pts."""
    tp = page.get_textpage()
    txt = tp.get_text_range()
    out = []
    for m in NAME_RE.finditer(txt):
        try:
            l, b, r, t = tp.get_charbox(m.start(2))
        except Exception:                      # noqa
            l = b = r = t = 0
        out.append((m.group(1).strip(), m.group(2).strip(),
                    (l + r) / 2, (b + t) / 2))
    return out


def _sanitize(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").upper()


def split(path: str, out_dir: Path, scale: int = 3) -> list[dict]:
    pdf = pdfium.PdfDocument(path)
    dest = out_dir / Path(path).stem
    dest.mkdir(parents=True, exist_ok=True)
    records, n = [], 0
    for pi in range(len(pdf)):
        page = pdf[pi]
        pw, ph = page.get_size()
        rects = _card_rects(page, pw)
        if not rects:                          # blank back / no cards
            continue
        people = _people(page)
        pil = page.render(scale=scale).to_pil()
        for (l, b, r, t) in rects:
            who = next((p for p in people if l <= p[2] <= r and b <= p[3] <= t),
                       None)
            n += 1
            name = who[0] if who else ""
            pp = who[1] if who else ""
            crop = pil.crop((int(l * scale), int((ph - t) * scale),
                             int(r * scale), int((ph - b) * scale)))
            stem = f"{n:03d}"
            if name or pp:
                stem += "_" + "_".join(filter(None, [_sanitize(name), _sanitize(pp)]))
            crop.save(dest / f"{stem}.png")
            records.append({"file": f"{stem}.png", "page": pi,
                            "name": name, "passport": pp})
    return records


def main():
    ap = argparse.ArgumentParser(description="Split SISKOPATUH card sheets")
    ap.add_argument("path")
    ap.add_argument("-o", "--output", default="cards_out")
    ap.add_argument("--scale", type=int, default=3, help="render scale (quality)")
    args = ap.parse_args()
    p = Path(args.path)
    files = sorted(p.rglob("*.pdf")) if p.is_dir() else [p]
    total = 0
    for f in files:
        recs = split(str(f), Path(args.output), args.scale)
        total += len(recs)
        named = sum(1 for r in recs if r["name"])
        print(f"{f.name}: {len(recs)} cards ({named} named)", file=sys.stderr)
    print(f"done: {total} cards -> {args.output}/", file=sys.stderr)


if __name__ == "__main__":
    main()
