# Build-system architecture

The pattern proven in production: one shared brand module, one generator
script per deck, zero hand edits to the .pptx. This file describes the
module's parts and the code patterns that matter. Names are suggestions;
the responsibilities are not.

## Module layout (brand.py)

### Constants

- Palette as `RGBColor` constants plus hex-string twins (python-pptx wants
  RGBColor for fonts, raw hex for fill XML helpers). Include the documented
  tint ramps as dicts (e.g. `GRAY_TINTS = {100: 'F0F0F0', ...}`) and treat
  anything outside them as a build error.
- Geometry: `SLIDE_W, SLIDE_H` (13.333 x 7.5 for 16:9), `MARGIN`,
  `CONTENT_W = SLIDE_W - 2 * MARGIN`, and `FLOOR_PT` (minimum font size).
- Font roles: body font, and the display font for hero numerals only.
  If the brand font is not installed, use the brand's sanctioned fallback
  everywhere; never mix a fake substitute with the real font.

### Measured text fitting (the heart of the module)

Measure with PIL against the real font files, not heuristics:

```python
from PIL import ImageFont

FONT_FILES = {
    ('Arial', False): '/System/Library/Fonts/Supplemental/Arial.ttf',
    ('Arial', True): '/System/Library/Fonts/Supplemental/Arial Bold.ttf',
    ('Arial Black', False): '/System/Library/Fonts/Supplemental/Arial Black.ttf',
}

def _font(name, bold, size_pt, scale=4):
    return ImageFont.truetype(FONT_FILES[(name, bold)], int(size_pt * scale))

def wrap_lines(text, font_name, bold, size_pt, width_in, scale=4):
    # Greedy word wrap using real glyph metrics. Returns the wrapped lines.
    # Use ~0.97 of the box width as usable (renderers add internal padding).
    ...

def text_fits(text, font_name, bold, size_pt, w_in, h_in, line_spacing):
    lines = wrap_lines(text, font_name, bold, size_pt, w_in)
    needed = len(lines) * size_pt * line_spacing / 72.0
    return needed <= h_in and all_words_fit_on_one_line(...)
```

Then every text helper checks before writing and **raises** on failure:

```python
def add_text(slide, x, y, w, h, text, size, ...):
    if not text_fits(text, ...):
        raise ValueError(f'overflow at {size}pt in {w:.2f}x{h:.2f}in: {text[:80]!r}')
```

Why raise instead of shrink: silent shrink-to-fit is how decks end up with
9pt footnotes nobody approved. A raised error at build time forces the
right fix (shorter text or a redesigned slide) and costs seconds; a shipped
overflow costs a render-inspect-fix cycle or, worse, ships.

Also check the longest single word against the usable width: renderers
break long tokens (file names, snake_case identifiers) mid-word rather
than overflowing, which reads as a typo.

### Helper inventory

Build these once; deck scripts should never touch raw python-pptx shapes:

- `new_deck() / blank_slide(prs)`: 16:9 deck, blank layout
- `paint(slide, hex)`: full-bleed solid background
- `add_bg(slide, key)`: official background image, cover-cropped and
  cached; backed by a catalog dict recording per-image text color and
  whether the image already carries the logo
- `add_wordmark(slide, on_dark, corner, width_in)`: the extracted logo;
  never call on backgrounds whose catalog entry says they carry it
- `add_text(...)` / `add_rich(...)`: fit-checked plain and mixed-run text;
  `\n` starts a new paragraph
- `rect(...)`: flat shape with the LibreOffice shadow fix applied (see
  gotchas), plus line color/weight
- `shape_text(shape, text, ..., eff_w_in=None)`: fit-checked text inside a
  shape; callers pass the true effective width for non-rectangles
- `chevron(...)` and friends: autoshape wrappers whose labels are separate
  measured overlay textboxes (see gotchas for why)
- `arrow(x1, y1, x2, y2, ...)`: straight connector with an XML tailEnd
  triangle (python-pptx has no arrowhead API)
- `kpi_chip(...)`, `footer_band(...)`, `kicker_title(...)`: the deck's
  repeated composites, so spacing and accent rules are decided once
- `set_notes(slide, text)`: speaker notes; give every slide notes carrying
  the source citations so slide faces stay free of "Source:" lines

### Backgrounds and logo assets

Official background images vary: some carry the wordmark, some do not;
some demand white text, some dark. Encode this in a catalog dict
(`{key: {path, text, has_wordmark, notes}}`) and route all use through
`add_bg`, so a background swap cannot silently produce a double logo or
unreadable text. If no clean logo file exists, extract it from an official
asset by luminance keying, and verify the extraction by compositing it on
white, dark, and accent fields and looking at the renders.

## Generator scripts (build_<deck>.py)

- One function per slide, called in order from `main()`; save at the end.
- Deterministic: no `datetime.now()`, no randomness, no set/dict iteration
  where order matters. The certification pass pixel-diffs two independent
  builds; any nondeterminism fails it.
- All coordinates in inches as floats; lay slides out on paper (or in
  comments) before coding; compute derived positions instead of magic
  numbers where rows repeat.
- When a fix is needed after visual QA, change this script and rebuild.
  Never patch the .pptx.
