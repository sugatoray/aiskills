# Changelog

All notable changes to this skill are documented here.
Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.1.0] - 2026-12-06

### Added

- `/rexify` instructions: read the repo, pitch, write cited copy, render mockups, build,
  lint and review a landing page.
- `scripts/analyse_repo.py`: facts with sources from manifests, README, CI workflows and
  image folders.
- `scripts/build_page.py`: a twelve-section template renderer with copy lint (headline
  length, wordy blocks, filler words, missing or unknown sources, missing images or alt).
- `scripts/render.js`: HTML mockups to PNG with Playwright by default, an opt-in Sandom
  path used only with a WebGPU adapter, and looping MP4s from a virtual clock (`setT(t)`).
- `scripts/compare.js`: pixel-diff check of an HTML twin against a real screenshot.
- `scripts/review.js`: screenshots and checks at three widths.
- Ten original mockups, CSS tokens, a fictional example, and references.
- `--depth`: an optional 3D layer (`assets/template/depth.css`, `depth.js`). The hero
  becomes a tilted rig of layered cutouts (`hero.image`, `hero.panel`, `hero.badge`) that
  stands up as you scroll; `fullbleed.deck` fans three images; the callout art stands at
  an angle; cards tilt toward the pointer. Glows follow the theme accent, the hero and
  callout lie flat below 760px (a screenshot shrunk onto a 3D plane breaks up on phones),
  and nothing moves with reduced motion. Without `--depth` the page is
  unchanged.
- `render.js --cutout SELECTOR` (one element on a transparent background, for layering)
  and `--at SECONDS` (a still at a moment of the `setT` clock).
- `review.js` also fails on script errors.
- Focus blur on the `--depth` hero: the main window fades into a blurred twin toward its
  far edge while tilted, and clears as it stands up.
- `macro.html`, an eighth mockup: the UI laid flat under a locked, low-angle camera with a
  fixed focus band. Rows change state and slide between groups from `data-at` timelines,
  the changing row lifted over the others, on the virtual clock with a seamless
  `LOOP_SECONDS`. `fullbleed.image` can carry a `video`.
- `icon-tile.html`, a ninth mockup: the app icon as a thick, glossy tile at an angle, with a
  side built from stacked layers and a ground shadow, for cutting out. `icon-capsule.html`
  gains the same glossy face.
- `--layout panels` (`assets/template/panels.css`): a page of rounded panels with a
  three-pane hero (`hero.icon`, a stage that can play `hero.image.video`, and `hero.device`
  on its own pane), dark product panels, two-up callout and showcase, a centred detail grid
  and a one-row cta. It does not combine with `--depth`. Panels are dark by default;
  `--mode light` gives a white page with light copy panels. A switch in the nav lets the
  visitor flip between the two; the built mode is the default, the choice is kept for the
  next visit and applied before the page is drawn. `--no-switch` leaves it out.
- Laptop pass on the panels page (1280×800 and up): a wide hero without a device (the
  pitch as a row with a two-line headline and one row of buttons, the shot shown whole on a
  full-width stage, no second icon when the nav has the logo); titles a step above muted
  leads; features and details split title from content, with one alignment; a
  `walkthrough.media` shot beside the steps and code boxes sized for commands; the
  full-bleed shot within 62% of the window; the maker not printed twice in the footer.
- `review.js` checks 1280 too and fails a product shot (`data-shot`) whose text would read
  below 11 pixels, from its `text_px` and `design_width`; the lint flags a shot shown twice.
  The default persona's checklist adds both.
- Light versions of product shots: `render.js --mode light`, light colours in the terminal,
  code card, flow and macro mockups, and `light`/`light_video` on `hero.image`,
  `walkthrough.media`, `callout.image` and `fullbleed.image`, swapped in by the page's light
  mode. The lint checks the files and asks for `light_video` beside a video.
- `scripts/interview.py`: the questions only the owner can answer (audience, dark or light,
  a switch, layout, a phone picture, references, moving pictures, one file), asked in plain
  words with a suggestion read from the facts and its reason, kept in `landing/answers.json`;
  `build_page.py --answers` builds from them (a flag given on the command line wins) and names
  any question still open.
- The recorded process: `render.js`, `build_page.py` and `single_file.py` take `--record
  FILE` (or `REXIFY_RECORD`) and write each step into `landing/build.sh`
  (`scripts/record.py`): paths inside the page's folder relative, the skill as `$REXIFY`, a
  step run again replacing its line, renders before the build. `bash landing/build.sh`
  makes the same page again from anywhere.
- `review.js` reviews what a person sees: the first screen at real screen shapes
  (`--screens`; the hero's product shot must start on it, and on a panels page be no taller
  than the window below the pinned nav), both modes of a page with a switch, motion (a
  poster for every video, no empty first frame; a jump at the start or at the loop's seam is
  noted, with ffmpeg) and weight (first-load megabytes against `--budget`, and nothing
  hidden fetched). A broken picture counts where it is shown, and lazy pictures are loaded
  before they are checked.
- `review.js` writes to `review/` beside the page when `--out-dir` is not given, not to the
  folder it is run from.
- `scripts/single_file.py`: folds a built page into one HTML file (CSS inlined, images and
  videos as data: URIs, `--webp` for smaller PNGs), and
  `assets/examples/aiskills-landing/`: the aiskills landing page made that way
  (`aiskills-landing.html`, left out of the npm package), its sources and `build.sh` in
  `src/`, and its tests in `tests/`.
- The hidden mode's videos load lazily: they keep their addresses in `data-src` and
  `data-poster` until the switch shows them, and the hidden ones pause.
- The wide hero's stage fits the window below the nav at any desktop size: the shot is held
  to the window's height, centred, and never enlarged past its own pixels.
- `render.js --loop --start SECONDS` (or the page's `window.LOOP_START`) opens a loop at
  that moment, poster included; `flow.html` opens on its finished picture, so a hero never
  starts on an empty stage.
- `--mobile=false` leaves the device demo (`hero.device`) out of the page, and the lint
  stops asking for its image: a project with nothing to show on a phone gets a two-pane
  hero (pitch and stage).
- `--persona` and `references/art-direction.md`: the page is designed as a persona. The
  default is a design lead who makes the product the hero, with decision rules and a
  review checklist; `scripts/persona.py` writes the brief to `landing/persona.md`. A
  Markdown file or a role replaces it, and the house checks (facts, alt text, widths,
  reduced motion, contrast) hold for any persona.
- `flow.html`: one command told as a loop: typed, its parts bracketed, the package saved
  to one folder, the matched items filling it one by one, and each target registering.
- `intro.relay`: two intro loops take turns, with a bridge between them naming each step;
  the step playing is lit and fills as it plays, the resting tile dims to its poster, and
  nothing plays with reduced motion.
- `hero.backdrop.light`: a light-mode wallpaper for panels pages; each mode shows its own.
- Two-tone headings: `hero.headline_dim` and `title_dim` on intro, features, walkthrough,
  platforms and grid, set in the muted colour; the headline lint counts both parts.

- Facts that carry meaning: `analyse_repo.py` adds `aliases` (other names for the same
  command, with the shortest), `mobile` (evidence that anything runs on a phone) and `ui`
  (evidence of a screen to show). The interview suggests from them, and the lint flags a
  line that types a command by another of its names.
- `scripts/versions.py`: keep each round in `landing/versions/vN` with a note
  (`snapshot`), list them, put the same review screenshot of two rounds side by side
  (`compare`), and lay pictures out on one contact sheet (`sheet`). Needs Pillow for
  pictures.
- `scripts/doctor.py`: checks Python, Node, Playwright, ffmpeg and Pillow before the work,
  and reference pages with `--ref`, saying what each is for, what is skipped without it and
  how to get it.
- `scripts/reference.js URL --out-dir DIR`: pictures of a page the user likes (first screen
  and whole page, desktop and phone) and a `NOTES.md` of what to borrow and what never to
  take. Keeps no copy of the page's text.
- `references/guiding.md`: three checkpoints with pictures (the pitch, the images on one
  sheet, the first build at a real laptop size in both modes) and a glossary of plain words.
- `SKILL.md`: the workflow starts with `doctor.py`, asks before it designs, looks at
  reference pages, and stops at the three checkpoints; new rules **Plain words.**,
  **Keep the project clean.** and **Never overwrite a round.**; a `--ref` option.
- `assets/examples/pptxdiff-landing/`: the landing page for pptxdiff, a web app, with every
  product shot photographed from the real app (`src/capture.js`), made through the whole
  workflow: doctor, facts, interview, pitch, build, review and one file. Its full-width
  loop lays real stills of the app under an angled camera (`src/mockups/angle.html`), cut as
  one pass that opens and closes on its poster: the camera follows the approvals with focus
  pulls, leaves north-east, and glides back in from the south-west on a curved path. Its icon is
  cut out along its orange border (`src/cut_icon.py`), with no white corners. Its walkthrough
  installs with npm, Homebrew or the VS Code extension.
- `fullbleed.image.focus`: which part of a shot to keep where the full-bleed panel crops it.

### Fixed

- Facts, found on pptxdiff: the README's intro skips HTML comments, link definitions and
  alert boxes (it read badge links and a warning as the intro); `pip install` comes from a
  `pyproject.toml` only when it installs a command or the README says so, and `uv init`'s
  placeholder description is skipped; an HTML app in package.json's `files` and pictures of
  screens count as `ui`.
- `render.js` with no `--out` or `--out-dir` writes beside its mockup, not in the folder it
  was run from. A test runs the whole workflow from another folder and checks nothing is
  left there or written into the skill.
- The three-pane panels hero is held to the window below the nav (80px, not 64px), so a
  720px laptop no longer hides its bottom under the nav; found by the new first-screen check.
- A light hero still (and its dark twin on a light page) is lazy-loaded, so the hidden mode's
  picture is not fetched; found by the new weight check.

- Intro tiles of different shapes (a 16:9 loop beside a 16:10 terminal) fill their frames
  instead of leaving a strip under the shorter one.
- From the default persona's review of the demo: the dark/light switch is a quiet icon that
  no longer competes with the primary button; in light mode the walkthrough is a light
  panel; on phones the callout's code card is cropped to reading size instead of shrunk.
- Long commands in the walkthrough wrap on narrow screens instead of running past the
  edge of their box.
