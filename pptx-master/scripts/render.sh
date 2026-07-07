#!/bin/bash
# Render a pptx to per-slide PNGs at 150dpi. Safe for concurrent use
# (unique LibreOffice profile per invocation avoids the profile lock).
# Usage: render.sh <path-to-pptx> <output-dir>
set -euo pipefail
PPTX="$1"
OUT="$2"
mkdir -p "$OUT"

SOFFICE=$(command -v soffice || echo /opt/homebrew/bin/soffice)
PDFTOPPM=$(command -v pdftoppm || echo /opt/homebrew/bin/pdftoppm)

PROFILE=$(mktemp -d)
"$SOFFICE" --headless -env:UserInstallation="file://$PROFILE" \
  --convert-to pdf --outdir "$OUT" "$PPTX" >/dev/null 2>&1
rm -rf "$PROFILE"
BASE=$(basename "$PPTX" .pptx)
"$PDFTOPPM" -r 150 -png "$OUT/$BASE.pdf" "$OUT/slide"
echo "rendered: $(ls "$OUT" | grep -c '\.png$') pages -> $OUT"
