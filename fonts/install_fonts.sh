#!/bin/sh
# Install the repo's Marathi fonts (Sakal Marathi, C-DAC, SIL OFL 1.1) for LibreOffice PDF previews.
# Run once per container: sh fonts/install_fonts.sh
set -e
D="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$HOME/.fonts"
cp "$D"/sakal-marathi/*.TTF "$HOME/.fonts/"
fc-cache -f >/dev/null
fc-list | grep -i "sakal marathi" >/dev/null && echo "Sakal Marathi installed"
# Marathi OCR data for tesseract (tools/build_text_cache.py uses -l mar+eng); without it OCR output is Latin garbage.
T=$(tesseract --list-langs 2>/dev/null | head -1 | sed -n 's/.*"\(.*\)".*/\1/p')
if [ -n "$T" ] && ! tesseract --list-langs 2>/dev/null | grep -qx mar; then
  cp "$D/../tools/tessdata/mar.traineddata" "$T/" 2>/dev/null || sudo cp "$D/../tools/tessdata/mar.traineddata" "$T/"
fi
tesseract --list-langs 2>/dev/null | grep -qx mar && echo "tesseract mar installed"
