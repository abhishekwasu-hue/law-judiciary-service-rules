#!/bin/sh
# Install the repo's Marathi fonts (Sakal Marathi, C-DAC, SIL OFL 1.1) for LibreOffice PDF previews.
# Run once per container: sh fonts/install_fonts.sh
set -e
D="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$HOME/.fonts"
cp "$D"/sakal-marathi/*.TTF "$HOME/.fonts/"
fc-cache -f >/dev/null
fc-list | grep -i "sakal marathi" >/dev/null && echo "Sakal Marathi installed"
