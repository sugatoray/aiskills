# pptxdiff landing page

A real page made with rexify: the landing page for
[pptxdiff](https://github.com/sugatoray/pptxdiff), a diff tool for PowerPoint decks, as one
HTML file. Open `pptxdiff-landing.html` in a browser; it loads nothing from the network.

Where the aiskills example draws its pictures as mockups, this one photographs the product
itself: pptxdiff is a web app with a sample deck built in, so `src/capture.js` opens the real
app headless and takes every product shot from it, in its own light and dark modes. The hero
loop is the app at work: rows of its differences list picked in turn, each change outlined
on both slides. The full-width loop is the same app seen at a low angle, cut as one pass of a camera. It
opens on the poster: the all-pairs view, settled. The camera creeps down the list after the
reviewer and pulls focus to each slide pair just before it is approved, a little faster each
time. Then it carries on north-east and climbs away, dips to the background, and glides back
in from the south-west on a curved path, like a satellite passing over the earth, to land on
the first frame again. It is rendered at 60 frames a second and blended to 30, for motion blur.

It is a panels page (`--layout panels --mobile=false`) that opens dark, with the dark/light
switch. Those choices are the interview's answers, kept in `src/answers.json`.

## Layout

| Path | What it is |
| --- | --- |
| `pptxdiff-landing.html` | The page, its CSS, images and videos in one file (about 2.5 MB). Left out of the npm package. |
| `src/copy.json` | The copy, every claim citing a file in the pptxdiff repository. Its walkthrough installs with npm, Homebrew (the formula install that works before a tap exists) or the VS Code extension, each from pptxdiff's own docs. |
| `src/answers.json` | The interview: who the page is for, dark first, a switch, panels, no phone picture, loops, one file. |
| `src/capture.js` | Opens the real app from a pptxdiff checkout and photographs the slide pair (with its loop), the differences list and the all-pairs view, in light and dark, and lays the all-pairs stills on the angled plane, one pass of its camera, for the full-width loop. |
| `src/mockups/` | The two wallpapers, the code card with the README's getting-started commands, and `angle.html`, the low camera that the all-pairs stills are laid under, with the camera's pass: its moves, focus pulls and timing. |
| `src/icon.png` | pptxdiff's own icon, from its `docs/assets/`. |
| `src/cut_icon.py` | Cuts the icon out along the outside of its orange border, so it has no white corners on the dark panels; the source stays as pptxdiff has it. |
| `src/build.sh` | Captures, renders, builds and lints the page against the pptxdiff repository, and folds it into `pptxdiff-landing.html`. |
| `tests/` | Checks the sources and the page. |

## Rebuild

pptxdiff lives in its own repository, so the build needs a checkout of it (Python 3.11+,
Pillow, Node with Playwright and Chromium, and ffmpeg; about ten minutes):

```sh
git clone --depth 1 https://github.com/sugatoray/pptxdiff ../pptxdiff
skills/web/landing/rexify/assets/examples/pptxdiff-landing/src/build.sh --repo ../pptxdiff
skills/web/landing/rexify/assets/examples/pptxdiff-landing/src/build.sh --dry-run   # list what it makes
```

## Test

```sh
python3 -m unittest discover -s skills/web/landing/rexify/assets/examples/pptxdiff-landing/tests
PPTXDIFF_REPO=../pptxdiff REXIFY_EXAMPLE_BUILD=1 python3 -m unittest discover -s skills/web/landing/rexify/assets/examples/pptxdiff-landing/tests
```

Without `PPTXDIFF_REPO`, the checks that read the pptxdiff repository are skipped.
