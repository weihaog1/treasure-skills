---
name: pptx-master
description: Build .pptx decks that are visually flawless and brand-exact, using deterministic python-pptx generators, a shared brand module with measured text fitting, and a mandatory render-inspect-fix loop that only ends after two consecutive clean passes (a zero-defect full visual read, then a pixel-identical no-change regeneration). Use this skill whenever the user asks for a polished, branded, executive-facing, or high-stakes presentation; asks to QA, fix, or "make perfect" the visuals of an existing .pptx; complains that generated slides overflow, look off, or break brand rules; or wants a final visual certification pass on a deck produced by any other tool (including ppt-master SVG exports or the pptx skill). If a deck's visual quality matters at all, use this skill rather than generating slides blind.
compatibility: Requires the ppt-master skill (https://github.com/hugohe3/ppt-master) as its companion generator. Also needs python-pptx and Pillow, plus LibreOffice (soffice) and pdftoppm for rendering.
---

# pptx-master: pixel-perfect deck building with a render-verify loop

The core insight of this skill: **code that builds slides cannot be trusted;
only rendered pixels can.** python-pptx will happily write text that
overflows its box, colors that violate the brand, labels that wrap mid-word,
and shadows you never asked for. PowerPoint will not warn you. The only way
to ship a flawless deck is to render every slide to an image, look at every
image, fix the generator, and repeat until nothing is left to find, then
prove the build is deterministic.

The workflow has five phases. Phases 3 and 4 (the visual QA loop and
certification) are mandatory and are where most of the value lives. Never
declare a deck done without them.

## Requirements

This skill requires the **ppt-master** skill as its companion generator:
install it from https://github.com/hugohe3/ppt-master. ppt-master turns
source documents (PDF/DOCX/URL/Markdown) into designed decks; pptx-master
supplies the native python-pptx build system and the render-verify loop
that certifies the final .pptx, whichever path produced it.

Tooling: python-pptx and Pillow (`pip install python-pptx pillow`), plus
LibreOffice (`soffice`) and `pdftoppm` on PATH for rendering.

## Phase 0: fact pack and design spec first

Before writing any slide code, establish two documents (ask for them or
build them from the user's sources):

- **Fact pack**: the only numbers, claims, and names allowed on slides, each
  traceable to a source. During QA you will fact-check slide text against
  this pack; a beautiful slide with an unverifiable number is a defect.
  Preserve honest caveats (e.g. a raw first-pass score next to the polished
  post-fix score); removing them is how decks lose credibility.
- **Design spec**: exact palette hexes (including which tints are allowed
  and where), font roles and the minimum point size (14pt is a good floor),
  logo/wordmark rules (typically exactly once per slide), casing rules,
  banned characters (em/en dashes, emojis, ALL-CAPS phrases are common
  bans), and which background assets carry the logo already.

## Phase 1: build a shared brand module, then deterministic generators

Write one `brand.py`-style module that every deck script imports, so brand
decisions live in exactly one place. Then write one generator script per
deck; running the script must fully regenerate the .pptx from scratch.
Never hand-edit the .pptx: every fix goes into the generator, otherwise
fixes are lost on the next build and determinism (Phase 4) is impossible.

The single most valuable component is a **fit-checked text helper**: measure
text with PIL against the real font files (real TTF metrics, not
guesswork), and **raise an exception** when text cannot fit at or above the
size floor. Never silently shrink or clip; a raised error forces a redesign
of the slide, which is the correct fix. This converts the most common
failure mode of generated decks (overflow and microtext) into a build error
caught before any render.

Read `references/build-system.md` for the module architecture, helper
inventory, and the measurement code pattern. Determinism rule for the
generators: no timestamps, no randomness, no dict-ordering dependence; the
same script must produce a pixel-identical render every run.

## Phase 2: render every slide

Use `scripts/render.sh <deck.pptx> <outdir>`: LibreOffice headless converts
to PDF (with a unique throwaway profile per invocation, so parallel renders
never fight over the profile lock), then pdftoppm rasterizes at 150dpi to
`slide-NN.png`. Adjust the soffice/pdftoppm paths for the machine if needed.

Keep every render pass in its own directory (`qa/<deck>/pass-1/`,
`pass-2/`, ...). The pass directories are the audit trail that lets you
prove what was checked and when.

## Phase 3: the iterative visual QA loop (mandatory)

Repeat until a full pass finds zero defects:

1. **Read every slide image, one by one.** Actually open and look at each
   PNG. Judge: overflow or clipped text, mid-word wraps, collisions and
   near-collisions, misaligned baselines (mixed-size numbers on one row are
   a classic), dead zones (an empty lower third reads as unfinished),
   off-palette colors, accent overuse, missing or duplicated logos, wrong
   casing, and whether the slide says what the outline intended.
2. **Crop and zoom before judging borderline details.** At 150dpi,
   thumbnails lie: tight kerning reads as typos, thin rules vanish,
   1px color differences are invisible. Before flagging (or passing) any
   suspected typo, hairline, or small label, crop the region and upscale it
   2x with PIL, and for suspected text errors also grep the deck XML for the
   actual string. A false defect report wastes a full fix-and-rerender
   cycle; a missed real defect ships. Both are prevented by the same habit:
   never judge borderline pixels from a full-slide thumbnail.
3. **Run the programmatic audit**: `scripts/audit_deck.py` checks what eyes
   are bad at: every font name against a whitelist, every run size against
   the floor, every solidFill hex against the palette, text-color pairs,
   banned characters (dashes, emojis, ALL-CAPS phrases), speaker-notes
   presence, and pictures-per-slide count (logo discipline). Pass the
   project's palette and font whitelist as arguments.
4. **Fact-check** every number and claim on the slide faces against the
   fact pack. Watch for silent rounding drift (e.g. "~3.5 to 4 min"
   becoming "~4 min": round in the flattering direction and you have
   invented a claim; write "under 4 min" or keep the range).
5. **Fix in the generator, re-render into a new pass directory, and repeat
   the full loop.** A pass that finds defects never counts as clean, even
   if the defects are small. Do not spot-check only the slides you fixed;
   fixes shift layouts and can break neighbors.

While looping, consult `references/gotchas.md`. It lists the traps that
cost real debugging time (LibreOffice rendering theme shadows that the code
never added, autoshape text areas being narrower than their bounding boxes,
long tokens wrapping mid-word) with their verified fixes. Skim it once
before Phase 1; it changes how you write the module.

## Phase 4: certification, two consecutive clean passes

A deck is certified only when both of these happen back to back:

1. **Clean pass**: one full Phase 3 loop iteration (every slide read,
   audit run, facts checked) with zero findings.
2. **Determinism pass**: regenerate the deck with no code changes, render
   fresh into a new pass directory, and pixel-diff every slide against the
   clean pass with `scripts/pixel_diff.py`. Every slide must be identical.
   This proves the build is reproducible and that the .pptx on disk is the
   one the generator produces, i.e. no untracked hand edits exist.

If either pass fails, fix and start the pair again. Record the whole
history (passes, defects found, fixes applied, retracted false flags) in a
`QA-REPORT.md` next to the deck; the report is what lets anyone trust the
certification later.

## Phase 5: hand off

Deliver: the .pptx, the generator scripts (so the deck is regenerable), the
qa/ pass directories, and QA-REPORT.md. If the deck came from another
generator (ppt-master, an old deck, a designer file) and you only ran
Phases 2 to 4 on it, say so in the report: certification then covers visual
and mechanical quality, not provenance of the content.

## Common defect checklist

These are the defects that actually occur, roughly ordered by frequency.
Scan for all of them on every pass:

- Text overflow or below-floor font sizes (prevented by the fit-checker,
  but check imported/legacy shapes)
- Mid-word wraps in narrow shapes; long tokens (file names, identifiers)
  wider than the effective text area
- Mixed-size values on one row with floating baselines: bottom-anchor the
  value boxes so numerals share a baseline
- Off-system colors: a hairline or fill that is close to, but not in, the
  documented ramp
- Secondary text in grays on dark themes when the brand only approves
  white/accent on dark; grays are usually structural-only
- Accent color used as a large field when the brand wants it as an accent
  (fix: neutral fill, accent outline, accent-colored header text)
- Rounded corners where the brand is angular (python-pptx defaults)
- Wrong casing (Title Case vs sentence case) drifting between slides
- Logo missing, duplicated, or colliding with header content; backgrounds
  that already carry the logo getting a second one
- Numbers on faces that do not sum, do not match the fact pack, or lost
  their honest caveat
- Dead lower thirds and under-filled cards; one crowded slide next to one
  empty one (rebalance, split, or merge)
- Em/en dashes, emojis, ALL-CAPS phrases where banned

## Scripts

- `scripts/render.sh <pptx> <outdir>`: parallel-safe pptx to PNG at 150dpi
- `scripts/audit_deck.py <pptx> [--fonts ...] [--fills ...] [--text-colors ...] [--min-pt 14] [--pics-per-slide 1] [--require-notes]`: mechanical brand audit, exits nonzero on findings
- `scripts/pixel_diff.py <dirA> <dirB>`: per-slide pixel identity check for the determinism pass
