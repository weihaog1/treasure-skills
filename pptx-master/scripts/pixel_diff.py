#!/usr/bin/env python3
"""Per-slide pixel identity check between two render directories.

Usage: pixel_diff.py <dirA> <dirB>

Compares every slide-*.png present in dirA against the same name in dirB
using PIL ImageChops. Exits 0 only if every pair is pixel-identical and
both directories contain the same slide set. This is the determinism half
of certification: build, render, rebuild with no changes, render again,
and require identity.
"""
import sys
from pathlib import Path

from PIL import Image, ImageChops


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    a_dir, b_dir = Path(sys.argv[1]), Path(sys.argv[2])
    a_pngs = sorted(p.name for p in a_dir.glob('slide-*.png'))
    b_pngs = sorted(p.name for p in b_dir.glob('slide-*.png'))
    ok = True
    if a_pngs != b_pngs:
        print(f'slide sets differ: {len(a_pngs)} vs {len(b_pngs)}')
        ok = False
    for name in a_pngs:
        if name not in b_pngs:
            continue
        a = Image.open(a_dir / name).convert('RGB')
        b = Image.open(b_dir / name).convert('RGB')
        if a.size != b.size:
            print(f'{name}: SIZE DIFF {a.size} vs {b.size}')
            ok = False
            continue
        bbox = ImageChops.difference(a, b).getbbox()
        print(f'{name}:', 'IDENTICAL' if bbox is None else f'DIFF {bbox}')
        ok = ok and bbox is None
    print('ALL IDENTICAL' if ok else 'MISMATCH FOUND')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
