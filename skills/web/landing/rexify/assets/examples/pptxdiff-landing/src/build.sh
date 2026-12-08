#!/usr/bin/env bash
# Rebuild pptxdiff-landing.html from src/: photograph the real pptxdiff app (dark and light,
# with a loop of its differences list), render the wallpapers and the code card, build the
# page with rexify from the recorded interview answers, lint it against the pptxdiff repo,
# and fold it into one HTML file.
#
#   src/build.sh --repo PPTXDIFF_CHECKOUT [--work DIR] [--out FILE] [--keep] [--dry-run]
#
# --repo  a checkout of github.com/sugatoray/pptxdiff (or set PPTXDIFF_REPO).
# --work  where the page and its images are built (default: a temporary folder, removed after
#         unless --keep). --out  the single file (default: ../pptxdiff-landing.html).
# --dry-run  list the images and videos it would make, and stop.
# Needs Python 3.11+, Pillow, Node with Playwright and Chromium, and ffmpeg. Takes a minute.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL="$(cd "$HERE/../../../.." && pwd)"
OUT="$HERE/../pptxdiff-landing.html"
REPO="${PPTXDIFF_REPO:-}"
WORK=""
KEEP=0
DRY=0
while [ $# -gt 0 ]; do
  case "$1" in
    --repo) REPO="$2"; shift 2 ;;
    --work) WORK="$2"; shift 2 ;;
    --out) OUT="$2"; shift 2 ;;
    --keep) KEEP=1; shift ;;
    --dry-run) DRY=1; shift ;;
    -h|--help) sed -n 2,13p "$0"; exit 0 ;;
    *) echo "build.sh: unknown option $1" >&2; exit 2 ;;
  esac
done
if [ "$DRY" = 1 ]; then
  node "$HERE/capture.js" --out-dir . --dry-run
  printf '%s\n' img/wallpaper.webp img/wallpaper-light.webp img/icon.webp img/code.png img/code-light.png
  exit 0
fi
if [ -z "$REPO" ] || [ ! -f "$REPO/src/pptxdiff/index.html" ]; then
  echo "build.sh: give --repo, a checkout of github.com/sugatoray/pptxdiff" >&2
  exit 2
fi
REPO="$(cd "$REPO" && pwd)"
if [ -z "$WORK" ]; then
  WORK="$(mktemp -d)"
  [ "$KEEP" = 1 ] || trap 'rm -rf -- "$WORK"' EXIT
fi
L="$WORK/landing"
mkdir -p "$L/img" "$L/mockups"
cp "$HERE/copy.json" "$HERE/answers.json" "$L/"
cp "$HERE"/mockups/*.html "$L/mockups/"
echo "building in $L"

R() { node "$SKILL/scripts/render.js" "$@" >/dev/null; }
webp() { ffmpeg -loglevel error -y -i "$1" ${3:+-vf scale=$3:-1} -quality 80 "$2"; }

# the app's own screens, and a loop of its differences list
node "$HERE/capture.js" --repo "$REPO" --out-dir "$L" --angle "$L/mockups/angle.html" >/dev/null

# backdrops, the code card and the icon
R "$L/mockups/wallpaper.html" --width 1600 --height 1200 --out "$L/img/wallpaper.png"
R "$L/mockups/wallpaper-light.html" --width 1600 --height 1200 --out "$L/img/wallpaper-light.png"
webp "$L/img/wallpaper.png" "$L/img/wallpaper.webp" && rm -f -- "$L/img/wallpaper.png"
webp "$L/img/wallpaper-light.png" "$L/img/wallpaper-light.webp" && rm -f -- "$L/img/wallpaper-light.png"
R "$L/mockups/code.html" --cutout .card --scale 2 --out "$L/img/code.png"
R "$L/mockups/code.html" --cutout .card --scale 2 --mode light --out "$L/img/code-light.png"
python3 "$HERE/cut_icon.py" "$HERE/icon.png" "$L/img/icon.png"   # no white corners
webp "$L/img/icon.png" "$L/img/icon.webp" 256 && rm -f -- "$L/img/icon.png"

python3 "$SKILL/scripts/build_page.py" "$L/copy.json" --out "$L" --answers "$L/answers.json" --repo "$REPO"
python3 "$SKILL/scripts/single_file.py" "$L/index.html" --out "$OUT" --webp 80
