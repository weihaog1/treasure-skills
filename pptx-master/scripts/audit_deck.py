#!/usr/bin/env python3
"""Mechanical brand audit for a .pptx. Checks what eyes miss on renders.

Usage:
  audit_deck.py deck.pptx \
      --fonts "Arial" "Arial Black" \
      --fills FFFFFF 131313 2C2C2C 7855FA 5D5D5D D7D7D7 \
      --text-colors FFFFFF 7855FA 131313 \
      --min-pt 14 --pics-per-slide 1 --require-notes

Checks (each only when its arguments are provided):
  - every run's font name against --fonts
  - every run's size against --min-pt
  - every srgbClr value in slide XML against --fills union --text-colors
  - every explicitly colored run against --text-colors
  - em/en dashes and emoji in any run (always on)
  - ALL-CAPS multi-word phrases in any run (always on; single acronyms pass)
  - pictures per slide equals --pics-per-slide (logo discipline)
  - non-empty speaker notes when --require-notes

Exits 0 when clean, 1 with a finding list otherwise. Run it every QA pass;
it complements, never replaces, the visual read.
"""
import argparse
import re
import sys

from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.util import Pt

EMOJI_RE = re.compile(r'[\U0001F300-\U0001FAFF☀-➿]')
CAPS_RE = re.compile(r'\b[A-Z]{2,}(?:\s+[A-Z]{2,}){1,}\b')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pptx')
    ap.add_argument('--fonts', nargs='*', default=None)
    ap.add_argument('--fills', nargs='*', default=None)
    ap.add_argument('--text-colors', nargs='*', default=None)
    ap.add_argument('--min-pt', type=float, default=None)
    ap.add_argument('--pics-per-slide', type=int, default=None)
    ap.add_argument('--require-notes', action='store_true')
    args = ap.parse_args()

    fills = set(h.upper() for h in (args.fills or []))
    text_colors = set(h.upper() for h in (args.text_colors or []))
    fonts = set(args.fonts or [])
    findings = []

    def walk(shapes, sl):
        for sh in shapes:
            if sh.shape_type == 6:
                walk(sh.shapes, sl)
                continue
            if not sh.has_text_frame:
                continue
            for p in sh.text_frame.paragraphs:
                for r in p.runs:
                    t = r.text
                    if fonts and r.font.name and r.font.name not in fonts:
                        findings.append((sl, 'font', r.font.name, t[:40]))
                    if args.min_pt and r.font.size and r.font.size < Pt(args.min_pt):
                        findings.append((sl, 'size', f'{r.font.size.pt}pt', t[:40]))
                    if text_colors:
                        try:
                            col = r.font.color
                            if col and col.type is not None and col.rgb is not None:
                                h = str(col.rgb).upper()
                                if h not in text_colors:
                                    findings.append((sl, 'text-color', h, t[:40]))
                        except Exception:
                            pass
                    if '—' in t or '–' in t:
                        findings.append((sl, 'dash', '', t[:60]))
                    if EMOJI_RE.search(t):
                        findings.append((sl, 'emoji', '', t[:60]))
                    for c in CAPS_RE.findall(t):
                        findings.append((sl, 'caps-phrase', '', c))

    prs = Presentation(args.pptx)
    for i, slide in enumerate(prs.slides, 1):
        walk(slide.shapes, i)
        if fills:
            allowed = fills | text_colors
            for el in slide.shapes._spTree.iter(qn('a:srgbClr')):
                v = (el.get('val') or '').upper()
                if v not in allowed:
                    findings.append((i, 'srgbClr', v, ''))
        if args.pics_per_slide is not None:
            n = sum(1 for sh in slide.shapes if sh.shape_type == 13)
            if n != args.pics_per_slide:
                findings.append((i, 'pic-count', str(n), ''))
        if args.require_notes:
            if not slide.has_notes_slide or \
                    not slide.notes_slide.notes_text_frame.text.strip():
                findings.append((i, 'notes', 'missing', ''))

    if findings:
        for f in findings:
            print('slide %2d  %-11s %-10s %s' % f)
        print(f'{len(findings)} finding(s)')
        sys.exit(1)
    print(f'AUDIT CLEAN on {len(prs.slides._sldIdLst)} slides')


if __name__ == '__main__':
    main()
