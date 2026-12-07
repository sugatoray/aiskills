#!/usr/bin/env bash
# Rebuild aiskills-landing.html from src/: render every shot and loop from the filled
# mockups (dark and light), build the page with rexify, lint it against the aiskills
# package, and fold it into one HTML file.
#
#   src/build.sh [--work DIR] [--out FILE] [--keep] [--dry-run]
#
# --work  where the page and its images are built (default: a temporary folder, removed after
#         unless --keep). --out  the single file (default: ../aiskills-landing.html).
# --dry-run  list the images and videos it would make, and stop.
# Needs Python 3.11+, Pillow, Node with Playwright and Chromium, and ffmpeg. Takes minutes.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL="$(cd "$HERE/../../../.." && pwd)"
REPO="$(cd "$SKILL/../../../.." && pwd)"
PACKAGE="$REPO/src/packages/aiskills"
OUT="$HERE/../aiskills-landing.html"
WORK=""
KEEP=0
DRY=0
while [ $# -gt 0 ]; do
  case "$1" in
    --work) WORK="$2"; shift 2 ;;
    --out) OUT="$2"; shift 2 ;;
    --keep) KEEP=1; shift ;;
    --dry-run) DRY=1; shift ;;
    -h|--help) sed -n 2,11p "$0"; exit 0 ;;
    *) echo "build.sh: unknown option $1" >&2; exit 2 ;;
  esac
done
if [ "$DRY" = 1 ]; then
  WORK="(work)"
elif [ -z "$WORK" ]; then
  WORK="$(mktemp -d)"
  [ "$KEEP" = 1 ] || trap 'rm -rf -- "$WORK"' EXIT
fi
L="$WORK/landing"
# render MOCKUP [render.js options] --out FILE; webp PNG WEBP [WIDTH]: a PNG as WebP
if [ "$DRY" = 1 ]; then
  # print each final file relative to the page: what copy.json may name
  R() { local a; for a in "$@"; do :; done; echo "${a#"$L"/}"; }
  webp() { echo "${2#"$L"/}"; }
else
  mkdir -p "$L/img" "$L/video" "$L/mockups"
  cp "$HERE/copy.json" "$L/copy.json"
  cp "$HERE"/mockups/*.html "$L/mockups/"
  R() { node "$SKILL/scripts/render.js" "$@" >/dev/null; }
  webp() { ffmpeg -loglevel error -y -i "$1" ${3:+-vf scale=$3:-1} -quality 80 "$2" && rm -f -- "$1"; }
  echo "rendering into $L"
fi
# backdrops and the icon
R "$L/mockups/wallpaper.html" --out "$L/img/wallpaper.png"
webp "$L/img/wallpaper.png" "$L/img/wallpaper.webp" 1600
R "$L/mockups/wallpaper-light.html" --width 1600 --height 1200 --out "$L/img/wallpaper-light.png"
webp "$L/img/wallpaper-light.png" "$L/img/wallpaper-light.webp"
R "$L/mockups/icon.html" --cutout .icon --out "$L/img/icon.png"
webp "$L/img/icon.png" "$L/img/icon.webp"

# each product shot: a poster still and a loop, in dark and in light
for mode in dark light; do
  sfx=""; [ "$mode" = light ] && sfx="-light"
  # hero: one command, saved and registered; the loop opens on its finished picture
  R "$L/mockups/flow.html" --at 9.1 --scale 2 --mode $mode --out "$L/img/flow$sfx.png"
  R "$L/mockups/flow.html" --loop --duration 12 --fps 24 --mode $mode --out "$L/video/flow$sfx.mp4"
  # walkthrough: the terminal running the steps
  [ "$mode" = dark ] && still="terminal-done" || still="terminal-light"
  R "$L/mockups/terminal.html" --at 11.0 --scale 2 --mode $mode --out "$L/img/$still.png"
  R "$L/mockups/terminal.html" --loop --duration 11.14 --fps 24 --mode $mode --out "$L/video/terminal$sfx.mp4"
  # callout: the README's install examples as a code card
  R "$L/mockups/code.html" --cutout .card --scale 2 --mode $mode --out "$L/img/code$sfx.png"
  # full bleed: the macro close-up; its poster is the loop's first frame
  R "$L/mockups/macro.html" --at 0 --mode $mode --out "$L/img/macro$sfx.png"
  R "$L/mockups/macro.html" --loop --duration 16.5 --fps 24 --mode $mode --out "$L/video/macro$sfx.mp4"
done
[ "$DRY" = 1 ] && exit 0
rm -f -- "$L"/video/*.poster.png

python3 "$SKILL/scripts/build_page.py" "$L/copy.json" --out "$L" --layout panels --mobile=false --repo "$PACKAGE"
python3 "$SKILL/scripts/single_file.py" "$L/index.html" --out "$OUT" --webp 80
