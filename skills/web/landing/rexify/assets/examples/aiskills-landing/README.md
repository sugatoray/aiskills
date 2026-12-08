# aiskills landing page

A real page made with rexify: the landing page for
[`@sugatoray-ai/aiskills`](../../../../../../../src/packages/aiskills), as one HTML file.
Open `aiskills-landing.html` in a browser; it loads nothing from the network.

It is a panels page (`--layout panels --mobile=false`) with the dark/light switch. Each
product shot has a light version, and the hidden mode's videos load only when the switch
shows them.

## Layout

| Path | What it is |
| --- | --- |
| `aiskills-landing.html` | The page, its CSS, images and videos in one file (about 5 MB). Left out of the npm package. |
| `src/copy.json` | The copy, every claim citing a file in the aiskills package. |
| `src/mockups/` | The filled mockups: `flow.html` (hero), `terminal.html` (walkthrough), `code.html` (callout), `macro.html` (full bleed), the two wallpapers and the icon. |
| `src/build.sh` | Renders every still and loop in dark and light, builds and lints the page, and folds it into `aiskills-landing.html`. |
| `tests/` | Checks the sources and the page. |

## Rebuild

From the repository root (needs Python 3.11+, Pillow, Node with Playwright and Chromium, and
ffmpeg; takes a few minutes):

```sh
skills/web/landing/rexify/assets/examples/aiskills-landing/src/build.sh
skills/web/landing/rexify/assets/examples/aiskills-landing/src/build.sh --dry-run   # list what it makes
skills/web/landing/rexify/assets/examples/aiskills-landing/src/build.sh --work /tmp/aiskills-landing --keep
```

## Test

```sh
python3 -m unittest discover -s skills/web/landing/rexify/assets/examples/aiskills-landing/tests
REXIFY_EXAMPLE_BUILD=1 python3 -m unittest discover -s skills/web/landing/rexify/assets/examples/aiskills-landing/tests  # with a full rebuild
```
