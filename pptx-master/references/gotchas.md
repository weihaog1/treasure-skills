# Gotchas: rendering and layout traps with verified fixes

Every item here cost real debugging time in production. Each one was
discovered by looking at rendered pixels, not by reading code; that is the
whole argument for the render-verify loop.

## LibreOffice rendering traps

### 1. Theme shadows appear on shapes you never gave shadows

Symptom: rectangles render with a drop shadow even though the code set
`shape.shadow.inherit = False` and the XML contains an empty
`<a:effectLst/>`.

Cause: LibreOffice honors the shape's theme style reference
(`<p:style>` with an `effectRef`) even when an empty effect list is
present. PowerPoint resolves this differently, so the deck looks different
per renderer, which is exactly what you cannot ship.

Fix: strip the style element inside the rect helper:

```python
from pptx.oxml.ns import qn
el = shape._element
style = el.find(qn('p:style'))
if style is not None:
    el.remove(style)
```

Then set fill and line explicitly. Do this in the shared helper so every
shape gets it.

### 2. Autoshape text areas are much narrower than the bounding box

Symptom: chevron/pentagon labels wrap mid-word ("evidenc-e") even though
the measured bounding box has room.

Cause: for pointed autoshapes the usable text area excludes the points;
for a chevron the effective width is roughly `width - height` (the point
depth on each end).

Fix: do not put text inside the autoshape. Draw the shape, then place a
separate fit-checked textbox over it with the true effective width
(`eff_w = w - h * 0.95` worked for chevrons), and raise if the label
cannot fit at the floor size: the correct fix is a shorter label.

### 3. Long tokens wrap mid-word in narrow boxes

LibreOffice breaks words that exceed the line width instead of overflowing
(e.g. `execute_algorithm,` or a long file name in a 2in card). The
fit-checker must therefore check the longest token against the usable
width, not just the wrapped line count. Fix by shortening the token,
widening the box, or moving the token to speaker notes.

### 4. Parallel renders corrupt each other

`soffice --headless` uses a per-user profile with a lock; concurrent
conversions fail or hang. Fix: give every invocation a throwaway profile
(`-env:UserInstallation=file://$(mktemp -d)`), as scripts/render.sh does.

## Layout traps

### 5. Mixed-size values on one row float off the shared baseline

A row of KPI values where one is a word ("Read-only", 28pt) next to
numerals (40pt) renders with the word floating high. Fix: give every value
an equal-height box anchored bottom (`MSO_ANCHOR.BOTTOM`) so all values
sit on one baseline, labels in a separate row below.

### 6. Accent color drifts from accent to field

One accent-filled node in a diagram is a signature; an accent-filled row
or card the same width as the content column is a field and violates
restrained brand systems. Fix pattern that keeps emphasis without the
flood: neutral fill, 2pt accent outline, accent-colored bold header text.

### 7. Near-palette colors sneak in

A hairline at #E4E4E4 when the ramp defines #F0F0F0; a card at #242424
when the documented raised surface is #2C2C2C. Eyes cannot catch these on
a render; only the XML audit (every srgbClr against the whitelist) does.
This is why Phase 3 runs both the visual read and the mechanical audit.

## QA traps

### 8. 150dpi thumbnails produce false typo reports

Tight kerning at small sizes reads as missing letters ("Anti-fabication").
Two false flags cost two full re-review cycles before the rule was
adopted: before reporting any suspected typo, (a) crop the region and
upscale 2x with PIL, and (b) grep the deck XML for the actual string
(`unzip -p deck.pptx ppt/slides/slideN.xml | grep ...` or python-pptx).
Report only if both agree the text is wrong.

### 9. Fixes break neighbors

Rebalancing one card shifts the row; a divider added mid-deck renumbers
everything after it; a merged slide frees space that unbalances the next
slide. After any fix, re-read the whole deck, not just the fixed slide.
This is why passes are whole-deck passes.

### 10. Rounding drift in copy

"About 3.5 to 4 minutes" quietly becomes "about 4 minutes" after two
paraphrases, which rounds in the flattering direction. During fact-checks,
compare against the fact pack's exact wording and prefer bounded phrasing
("under 4 minutes") over rounded point values.

### 11. Numbers that must sum, must sum

Any set of counts presented as a breakdown (coverage grids, segmented
bars) gets summed during review and compared to the stated total. A grid
that sums to 29 under a "30 tickets" headline is a defect even if every
individual number is sourced; find the missing category rather than
fudging one.
