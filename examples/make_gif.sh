#!/bin/sh
# make_gif.sh OUT_DIR NAME  : OUT_DIR from claude_anim.py -> examples/gifs/NAME.gif (needs rsvg-convert, ffmpeg)
set -e; t=$(mktemp -d)
for f in "$1"/frames/f*.svg; do rsvg-convert -w 400 -b '#FAF9F5' "$f" -o "$t/$(basename "${f%.svg}").png"; done
ffmpeg -loglevel error -y -framerate 12 -i "$t/f%03d.png" -vf "split[a][b];[a]palettegen=max_colors=24[p];[b][p]paletteuse=dither=none" "$(dirname "$0")/gifs/$2.gif"
rm -rf "$t"
