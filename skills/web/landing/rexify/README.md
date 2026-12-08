# rexify

Turn a software project's repository into a launch-style landing page: a dark, image-led
single page with a big headline, original product mockups, a feature walkthrough with real
commands, platform badges and an install call to action. The output is one static
`index.html` with `styles.css` and local images, with nothing loaded from the network.

The style takes its cue from polished app launch pages. The words, images and code are
always the project's own: every claim cites a file in the repo, and every image is
rendered fresh from HTML mockups.

```text
/rexify ./my-project --out landing/ --loops --depth
```

## What it does

1. Reads the repo for facts (`scripts/analyse_repo.py`): name, install and CLI commands,
   README examples, platforms from CI, existing screenshots.
2. Pitches a headline and three features for your approval.
3. Writes `copy.json`, fills the HTML mockups, renders them with headless Chromium
   (`scripts/render.js`), and optionally renders looping MP4s on a virtual clock.
4. Builds the page from the template and lints the copy (`scripts/build_page.py --strict`).
   With `--depth`, it adds a 3D layer: the hero's windows sit at different depths on a
   tilted stage that stands up as you scroll, a deck of three views fans open, the
   callout art stands at an angle, and cards tilt toward the pointer. With
   `--layout panels`, it builds a page of rounded panels instead: a three-pane hero,
   deeper product panels, a macro loop and a glossy icon tile. Panels are dark by default;
   `--mode light` makes the page white, and a switch in the nav lets visitors flip it.
   The page is designed as a persona: by default the design lead in
   `references/art-direction.md`; `--persona` swaps in a brief of your own or a role.
5. Reviews it at 1440, 1280, 1024 and 390 pixels wide (`scripts/review.js`).

For a product with a real UI, it can build an HTML "twin" of the interface and check it
against a real screenshot with a pixel diff (`scripts/compare.js`).

## Requirements

- Python 3.11+ (standard library only).
- Node.js 18+ with Playwright and Chromium (`npx playwright install chromium`) for images
  and review.
- ffmpeg for looping videos (optional).
- Sandom with a WebGPU adapter (optional; `--renderer sandom`, falls back to Playwright).

## Install

After the change reaches the default branch:

```sh
npx skills add sugatoray/aiskills --skill rexify
npx skills add sugatoray/aiskills --skill rexify --global
```

To install from a branch, append `#<branch>` to the repository. For Claude Code, register
`/plugin marketplace add sugatoray/aiskills`, then `/plugin install landing-skills@sugatoray`.

## Layout

- `SKILL.md`: the instructions an agent follows.
- `scripts/`: analysis and page building (Python), rendering, twin check and review (Node).
- `assets/template/`: page shell, section partials, CSS tokens, the optional 3D layer
  (`depth.css`, `depth.js`) and the panel layout (`panels.css`, dark or light).
- `assets/mockups/`: window, terminal (looping), phone, code card, glass cards, glossy icon
  capsule, icon tile (thick and glossy, at an angle), wallpaper, and a macro shot (a locked
  close-up of a list whose rows change state, looping).
- `assets/examples/copy.example.json`: a complete, fictional example.
- `references/`: sections, copy format, facts schema, rendering, visual language, depth,
  panels.
- `tests/`: `python3 -m unittest discover -s skills/web/landing/rexify/tests -p 'test_*.py'`.
