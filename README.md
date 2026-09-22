# SISKOPATUH Card Splitter

Splits SISKOPATUH card-sheet PDFs (Umrah pilgrim **Jamaah** and officer
**Petugas** cards) into **one image per person**, named by holder.

Each A4 page holds up to a 3×3 grid of portrait ID cards; sheets are
double-sided (card fronts on odd sheet-sides, blank backs between). The last
front page may be partly filled.

## Usage

```bash
uv sync
uv run python split_cards.py "path/to/cards.pdf"                 # -> cards_out/
uv run python split_cards.py "sisko/" -o out --scale 3          # whole folder
```

Output: `out/<pdf-stem>/<NNN>_<NAME>_<PASSPORT>.png`, e.g.
`003_DURACHMAN_MUNTARI_Y0182907.png`.

## How it works (and why it's robust)

These are **born-digital PDFs**, so we use the PDF's own object coordinates
instead of rendering + image analysis:

- Each card is a placed **background image object**; its bounding box **is** the
  card rectangle — exact, scale-independent, no template matching or edge
  trimming needed.
- Empty grid slots and blank card-backs have **no** background image, so they're
  skipped automatically (card count always matches).
- The **text layer** gives each holder's name + `PASSPORT: …`; each is matched to
  its card by position (which card rectangle contains the passport text).
- Only the final crop is rasterised (pypdfium2 → Pillow), so the output is a
  clean, tight, high-resolution image of each card.

**Dependencies: `pypdfium2` + `pillow` only** — no OpenCV, no numpy, so it's
light on server CPU/memory.

**Design changes:** if SISKOPATUH restyles the cards, nothing here changes as
long as each card is still a placed background image with a text layer — the
anchor is the image *placement*, not its colours or layout. (If a future sheet
were a flat scan with no object structure, that would need a render+detect
fallback — not required for the current PDFs.)

## Result on the sample data

- Jamaah sheet: 40/40 cards, all named.
- Petugas sheet: 2/2 cards, all named.
