---
name: rexify
description: "Build a polished, single-page product landing page for a software project from its own source code: a dark, image-led launch page with a big headline, product mockups, a feature walkthrough, platform badges and an install call to action. Use when the user invokes /rexify or asks for a landing page, launch page, product page or marketing site for a repo, CLI, library or app. Reads the repo for facts, writes copy that cites its sources, renders original mockup images (and optional looping videos) with headless Chromium, builds a self-contained static page and reviews it at four widths."
license: MIT
compatibility: "Python 3.11+ (stdlib only) for analysis and page building; Node.js 18+ with Playwright and its Chromium for rendering, twin checks and review; ffmpeg for looping videos; Sandom with a WebGPU adapter is optional"
metadata:
  name: rexify
  type: skill
  author: sugatoray
  version: "0.1.0"
  source_url: "https://github.com/sugatoray/aiskills/tree/master/skills/web/landing/rexify"
---

# rexify

Turn a project's repository into a launch-style landing page: one static `index.html`
plus `styles.css`, original images, and nothing loaded from the network. Every claim on
the page comes from the repo, and every image is made fresh for this project.

Keep this file as the entry point. Read the references when a step needs them.

## Options

`/rexify [PATH-TO-REPO] [--out landing/] [--sections ...] [--renderer playwright|sandom] [--loops] [--depth] [--layout stack|panels] [--mode dark|light] [--no-switch] [--mobile=false] [--persona NAME|FILE|ROLE] [--ref URL ...]`

| Option | Default | Meaning |
| --- | --- | --- |
| path | current folder | The repository to describe. |
| `--out` | `landing/` | Where the page, images and review go. |
| `--sections` | chosen from the facts | Which optional sections to include (see `references/sections.md`). |
| `--renderer` | `playwright` | `sandom` is used only when a WebGPU adapter is found; otherwise Playwright, with a note. |
| `--loops` | off | Also render short looping MP4s for the intro media (needs ffmpeg). |
| `--depth` | off | Add the 3D layer: a tilted hero of layered cutouts that stands up on scroll, a fanned deck, an angled callout and tilting cards. See `references/depth.md`. |
| `--layout` | `stack` | `panels`: a page of rounded panels with a three-pane hero, deeper product panels and a closing row; it gets depth from a macro loop and an icon tile, not `--depth`. See `references/panels.md`. |
| `--mode` | `dark` | `light` gives the panels a white page and light copy panels (the product panels stay dark). Needs `--layout panels`. |
| `--no-switch` | off | Leaves out the dark/light switch a panels page puts in its nav. |
| `--mobile` | `true` | `--mobile=false` leaves out the device demo (`hero.device`): no phone pane, so the panels hero has two panes, a pitch and a stage. Use it when the project has nothing to show on a phone. |
| `--ref` | none | A page the user likes, looked at for its feel only (`scripts/reference.js`); repeatable. Its words, logos, pictures and layout are never used. |
| `--persona` | `references/art-direction.md` | Who designs the page. The default is a design lead who makes the product the hero. A Markdown file (`--persona=my-brief.md`) replaces it; any other text is read as a role (`--persona="editorial magazine art director"`) and becomes a brief for that role. The facts, copy rules and house checks hold whoever it is. |

## Rules that always hold

- **Facts come from the repo.** Every feature, step, highlight and platform cites a file
  (`"source": "README.md"`). If the repo doesn't say it, the page doesn't either.
- **Original work only.** Use the style, never another site's words, logos, icons,
  screenshots or video. Mockups show this project, its name and its real commands.
- **Short copy.** Headlines of eight words or fewer, body blocks under sixty words, no
  filler words (the lint lists them).
- **Self-contained output.** System fonts, local images, no CDNs, no trackers.
- **Ask before you pitch it as done.** Show the user the pitch (name, headline, lead,
  three features) before building the full page, and their answer decides the copy.
- **Plain words.** Speak to the user in their words, not the skill's: "the still picture
  shown before the video plays", not "poster". The glossary is in `references/guiding.md`.
  Stop at the three checkpoints there and show pictures, not file names.
- **Keep the project clean.** Everything goes under `landing/` (or `--out`): renders land
  beside their mockups, the review in `landing/review/`, reference pictures in
  `landing/reference/`. Nothing is written where a command is run, and nothing into this
  skill's folder.
- **Never overwrite a round.** Each version the user has seen is kept with
  `versions.py snapshot`, with a note of what changed and why, so any two can be compared.

## Workflow

Guide the user through it: `references/guiding.md` says what to show at each checkpoint
and which plain words to use.

0. **Check the tools.** `python3 scripts/doctor.py` (with `--ref URL` for each reference
   page the user named) says what is installed, what each tool is for, what is skipped
   without it and how to get it. Tell the user what is missing and what that costs them
   before any other work. `--strict` exits 1 if anything optional is missing too.
1. **Load the persona.** Run `scripts/persona.py --out landing/persona.md` (with
   `--persona` if given) and read the brief: by default `references/art-direction.md`. Design
   every later step as that persona. For a role, write its review checklist into the brief
   before designing.
2. **Read the repo.** Run `scripts/analyse_repo.py REPO --out landing/facts.json`.
   It collects name, description, licence, install commands, CLI commands, code
   examples, platforms (from CI), languages and existing screenshots, each with its
   source file, and what they mean for the page: other names for the same command
   (`aliases`), whether anything runs on a phone (`mobile`) and whether there is a UI to
   show (`ui`). Read the README yourself too; the script finds facts, you find the story.
   Schema: `references/facts-schema.md`.
3. **Ask before you design.** `python3 scripts/interview.py start landing/facts.json --out landing/answers.json`,
   then `interview.py ask landing/answers.json` lists the questions only the owner can
   answer (which name to show for the command, who the page is for, dark or light, a
   switch, the layout, a phone picture, reference pages, moving pictures, one file), each
   with a suggestion read from the facts and the reason. Ask them in those plain words,
   together with the pitch, and record the answers:
   `interview.py answer landing/answers.json mode=dark mobile=no` (or
   `interview.py accept` to take every suggestion the user agrees to). Never pick for
   them silently: the build names any question still open.
4. **Pitch.** (Checkpoint 1.) From the facts, write the name, a headline, a one-sentence
   lead and the three strongest features. Send it to the user with the questions and wait
   for their word.
5. **Look at reference pages, if any.** For each page the user likes,
   `node scripts/reference.js URL --out-dir landing/reference` saves pictures of its first
   screen and the whole page and a `NOTES.md` to fill in: what to borrow (pacing, contrast,
   scale, how pictures lead) and what never to take (its words, logos, pictures, layout).
   It keeps no copy of the page's text. A page this machine cannot reach exits 1 and says
   which host to allow.
6. **Pick sections.** Start from the order in `references/sections.md`: nav, hero, cta
   and footer always appear; add the rest only when the facts can fill them.
7. **Write `copy.json`.** Follow `references/copy-format.md`, using
   `assets/examples/copy.example.json` as the pattern. Set `theme.accent` from the
   project's own colour if it has one. Show every command by the name the user chose;
   the lint flags a line that types another of its names.
8. **Record every step.** `export REXIFY_RECORD=landing/build.sh` before rendering:
   `render.js`, `build_page.py` and `single_file.py` then each write the command they ran
   into `landing/build.sh` (or pass `--record landing/build.sh` to each). A step run again
   replaces its line, renders stay before the build, and paths inside `landing/` are
   relative, so `bash landing/build.sh` makes the same page again, from anywhere. Hand it
   over with the page; never rebuild from memory.
9. **Make the images.** (Checkpoint 2.) Copy the mockups you need from `assets/mockups/` into
   `landing/mockups/`, fill every `data-fill` element with this project's content, and
   render them: `node scripts/render.js landing/mockups/*.html --out-dir landing/img --scale 2`.
   When the product is itself a web page or app, photograph the real thing instead of a
   mockup: open it headless with Playwright, serving its files through request routing (no
   port, no server, nothing else on the network), find each part by its text, and take every
   shot in its own light and dark modes. A loop can be stills of it at work, joined with
   cross-fades and ending on its first frame. `assets/examples/pptxdiff-landing/src/capture.js`
   does this. When the product has a real UI that can't be opened that way, build an HTML twin of it and check it against a real
   screenshot with `node scripts/compare.js shot.png twin.html --diff diff.png` until it is
   under the threshold. Details, loops and the Sandom option: `references/rendering.md`.
   With `--depth`, render the hero's layers as cutouts on a transparent background:
   `node scripts/render.js landing/mockups/terminal.html --cutout .term --at 30 --scale 2 --out landing/img/hero.png`,
   and the same for a panel (`code-card.html --cutout .card`) and a badge
   (`icon-capsule.html --cutout .icon`). Details: `references/depth.md`.
   For a close-up, fill `macro.html` with the project's screen as a short story (rows that
   change state on a locked camera; `references/rendering.md`) and render it as a loop
   (`--loop --duration` its `LOOP_SECONDS`) or a still (`--at`) for `fullbleed.image`
   (with `video`). For the icon as a thick glossy tile, cut out `icon-tile.html`
   (`--cutout .icon-tile`); it suits the third hero pane of `--layout panels`. To show what
   one command does (saves, then registers), fill `flow.html` from the README and render it
   as a loop with a poster (`references/rendering.md`, Flow).
   On a panels page (which has the dark/light switch), render each product shot again with
   `--mode light` and give it as the shot's `light` (and `light_video`), so light mode shows
   light shots (`references/rendering.md`, Light versions). The hidden mode's videos
   load only when the switch shows them.
   Show the user every picture on one sheet before you build:
   `python3 scripts/versions.py sheet landing/img/*.png --out landing/review/sheet.png`.
10. **Build.** `python3 scripts/build_page.py landing/copy.json --out landing --answers landing/answers.json --repo REPO --strict`
   (the answers choose the layout, mode, switch and phone; a flag given here wins),
   adding `--depth` or `--layout panels` (with `--mode light` if asked) when asked for them
   (not `--depth` with panels).
   Fix every lint line (long headline, wordy block, missing source, missing image or alt),
   then build again.
11. **Review.** (Checkpoint 3.) `node scripts/review.js landing/index.html` (it writes to `landing/review/`, beside the page). It
   screenshots 1440, 1280, 1024 and 390 pixel widths and fails on broken images, missing alt
   text, sideways scroll or script errors, and at laptop widths on a product shot whose text
   would read below 11 pixels (give each shot its `text_px` and `design_width`,
   `references/copy-format.md`; render it at a size that fits where it is shown, or give it
   more room). It also reviews what a person sees: the first screen at real screen shapes
   (`--screens`, default 1280x720 up to 2560x1440 and a short, wide 2000x1100; the hero's
   product shot must start on the first screen, and on a panels page be no taller than the
   window), both modes of
   a page with a switch, motion (every video has a poster and does not open on an empty
   frame; a jump at the start or when a loop repeats is noted) and weight (what the first
   load fetches against `--budget` MB, default 15, and nothing hidden fetched). Look at the
   screenshots yourself against the
   review checklist and house checks in `landing/persona.md` (and
   `references/visual-language.md`), fix, and run it again.
   Send the user `landing/review/screen-1440x900.png` (and, with a switch, both modes),
   then keep the round: `python3 scripts/versions.py snapshot landing --note "first build"`.
   After each change they ask for, snapshot again and show the two side by side with
   `python3 scripts/versions.py compare landing v1 v2` (`versions.py list` names them).
12. **One file, if asked.** `python3 scripts/single_file.py landing/index.html --out landing/one-file.html --webp 80`
   folds the page, its CSS, images and videos into one HTML file (data: URIs; `--webp`
   re-encodes PNGs with Pillow). `assets/examples/aiskills-landing/aiskills-landing.html` is
   one: the aiskills page, built with `--layout panels --mobile=false` and light versions of
   its shots, by `assets/examples/aiskills-landing/src/build.sh`.
13. **Hand over.** Tell the user where the page is and that `bash landing/build.sh` makes it again, which sections it has, which images
   are mockups rather than real screenshots, and anything you could not check (for
   example, no browser available to render or review).

## When tools are missing

- Run `python3 scripts/doctor.py` first: it names each missing tool, what is skipped
  without it and how to get it, so this is found before the work, not half way through.
- No Chromium for Playwright: write the mockups and the page anyway, say the images and
  review were not rendered, and give the exact commands to run on a machine that has it.
- No ffmpeg: skip loops; stills are enough. The review also skips its motion checks.
- No Pillow: `single_file.py --webp` keeps the PNGs, and `versions.py compare` and
  `versions.py sheet` can't make their pictures; compare the review screenshots by eye.
- A reference page this machine can't reach: `reference.js` and `doctor.py --ref` name the
  host to allow; until then, ask the user to describe what they like about it.
- Sandom asked for without a GPU: `render.js` falls back to Playwright and logs why.

## Files

- `scripts/analyse_repo.py`, `scripts/build_page.py`, `scripts/persona.py`,
  `scripts/interview.py`, `scripts/record.py`, `scripts/doctor.py`, `scripts/single_file.py`,
  `scripts/versions.py`: stdlib Python (`single_file.py --webp` and `versions.py compare`
  and `sheet` need Pillow).
- `scripts/render.js`, `scripts/compare.js`, `scripts/review.js`, `scripts/reference.js`:
  Node, Playwright.
- `assets/template/`: page shell, section partials, `tokens.css`, `page.css`, and the
  optional 3D layer `depth.css` and `depth.js`, and the panel layout `panels.css`.
- `assets/mockups/`: window, terminal, phone, code card, glass cards, a glossy icon capsule,
  an icon tile (`icon-tile.html`: thick, glossy, seen at an angle), wallpaper, and a macro
  shot (`macro.html`: a locked low-angle camera on a list whose rows change state, loopable),
  and a flow (`flow.html`: one command typed, bracketed, saved to a folder and registered
  with its targets, loopable).
- `assets/examples/copy.example.json`: a complete, fictional example.
- `assets/examples/aiskills-landing/`: a real example. `aiskills-landing.html` is the
  aiskills landing page as one file (left out of the npm package, `.skillsignore`); `src/`
  holds what makes it (`copy.json`, the filled mockups and `build.sh`, which renders every
  shot and loop, builds, lints and folds the page); `tests/` checks both.
- `assets/examples/pptxdiff-landing/`: a second real example, for a project that is a web app:
  `pptxdiff-landing.html`, with every product shot photographed from the real app by
  `src/capture.js`, the interview's answers in `src/answers.json`, and `build.sh --repo`
  run against a pptxdiff checkout.
- `references/sections.md`, `references/copy-format.md`, `references/facts-schema.md`,
  `references/rendering.md`, `references/visual-language.md`, `references/depth.md`,
  `references/panels.md`, `references/art-direction.md` (the default persona),
  `references/guiding.md` (the checkpoints and the plain words).
