# Rendering images and loops

All imagery is made from HTML: the mockups in `../assets/mockups/`, filled with this
project's content and rendered to PNG. HTML scales to any size, takes the page's tokens,
and can be animated frame by frame.

## Stills

```sh
node scripts/render.js landing/mockups/window.html landing/mockups/terminal.html \
  --out-dir landing/img --scale 2
```

- Size comes from `--width/--height`, else the mockup's `<meta name="rexify:size">`, else 1600x1000.
- `--scale 2` doubles the pixels for sharp images on high-density screens.
- Each output prints one JSON line `{"file", "out", "renderer", "note"}`; `--log FILE` keeps them.

## Renderers

- **Playwright (default).** Headless Chromium. Needs `playwright` and its browser
  (`npx playwright install chromium`). This is the path the tests check.
- **Sandom (`--renderer sandom`).** HTML/CSS to pixels on WebGPU, no browser. Used only
  when a GPU adapter is found; otherwise, or if Sandom fails, the script falls back to
  Playwright and says why in the note. Sandom has no video output, so loops always use
  Playwright. Treat it as experimental.

## The twin check

When the product has a real interface, the best hero image is an HTML twin of it: the same
layout and type, rebuilt in HTML so it can be scaled, themed and animated.

1. Take a real screenshot of the app at a known size (for example 1440x900 at 2x).
2. Build the twin from `window.html` or `phone.html`, matching the screenshot's size.
3. Compare: `node scripts/compare.js shot.png twin.html --scale 2 --diff diff.png`.
   It prints `{"mismatch": 0.07, ...}` (the share of pixels that differ) and exits 1 when
   that is over `--threshold` (default 0.02). The diff image shows differences in red.
4. Fix what the red shows (spacing, font size, colours), compare again, repeat.

Aim for the layout, not for every pixel of text antialiasing: a `--tolerance` of 16 to 32
ignores small colour noise. Once the twin is close, change its content to the page's story.

## Loops on a virtual clock

A loop is rendered frame by frame, not recorded in real time, so every frame is exact and
the result doesn't depend on machine speed.

- The page defines `window.setT(t)`: given t in seconds, draw that frame. It must be a pure
  function of t, with no CSS animations, timers or `requestAnimationFrame`.
- `render.js --loop --duration 6 --fps 30` calls `setT(i / fps)` for each frame, takes a
  screenshot, and joins them with ffmpeg into `NAME.mp4` (H.264, yuv420p, muted).
  Frame 0 is saved as `NAME.poster.png`.
- `terminal.html` is the worked example: a typed command, a pause, its output, a blinking
  cursor, wrapping at the end of the script so the video loops cleanly.
- Use the poster as the intro tile's `src` and the MP4 as its `video`; the page plays it
  muted, looping and inline, and shows the poster until it starts.

## Macro shots

`macro.html` is a close-up: the project's screen laid flat and seen at a low angle by a
locked camera, sharp in a fixed band of focus and soft in front of and behind it. The
camera never moves. What moves is the product: rows change state, slide between groups
and light up as they change, so one loop tells a small, true story about what the
project does. A shot that only drifts back and forth says nothing.

- Fill its `<template data-fill="plane">` with the project's own screen. It is written once
  and cloned into a blurred copy and a sharp copy masked to the focus band.
- Group headings carry `data-group`; their order is the list order. Each row's `data-at`
  lists its states as `seconds|group|status|label`, separated by `;`, for example
  `0|saving|to ~/.config/app|9 skills; 4.4|registering|claude-code, codex|9 skills`.
  A changing row is lifted over the others as it moves; a heading with no rows fades out.
- Keep events at least a second apart, so each move settles before the next. Put the
  interesting group first: the focus band sits on the upper part of the list.
- Write only what the project does. For a CLI, show its real steps and nouns (the files it
  writes, the agents or targets it names), and say in the alt text that it is an
  illustration. Commands in the side pane come from the README.
- `window.LOOP_SECONDS` is one seamless loop: every event repeats each loop, so the frame
  at `LOOP_SECONDS` matches the frame at 0. Set it to cover the last event plus a beat.
- Use it as `fullbleed.image`, with `video` for the loop.

```sh
node scripts/render.js landing/mockups/macro.html --loop --duration 15.6 --fps 24 --out-dir landing/video
node scripts/render.js landing/mockups/macro.html --at 3 --scale 2 --out landing/img/macro.png
```

## Icon tile

`icon-tile.html` is the app icon as a thick, glossy tile seen from above at an angle, with
its shadow on the ground. The face takes `--accent` and `--accent-2`; the side is a stack
of thin layers, so it has real depth. Cut it out to float it on any panel:

```sh
node scripts/render.js landing/mockups/icon-tile.html --cutout .icon-tile --out landing/img/tile.png
```

`icon-capsule.html` is the same glossy face seen straight on, for the nav and the cta
(`--cutout .icon`).

## Flow

`flow.html` tells one command as a story, for the intro or any section whose point is
what one command does: the command types itself at a prompt and its three parts are
bracketed; the package appears and saves to one folder; the items the pattern matches fill
the folder one by one; lines draw out to the targets and each turns "registered". It holds,
then clears back to the empty prompt, so it loops.

Fill it from the README only: the command's three `data-part` spans (`package`: what is
installed, `pick`: the pattern, `targets`: where it registers), the package name, the
folder it saves to, the real names the pattern matches (up to ten fit) and one target per
name in the command. Render it as a loop and take the poster at about 0.7 of the loop,
when everything is in:

```sh
node scripts/render.js landing/mockups/flow.html --loop --duration 12 --fps 30 --out landing/video/flow.mp4
node scripts/render.js landing/mockups/flow.html --at 8.4 --scale 2 --out landing/img/flow.png
```

Beside another moving tile (a terminal loop), the eye has two things to follow. Pair it
with a still of the terminal (`--at` with its last frame), let it fill the panel alone, or
set `intro.relay` so the two take turns (`copy-format.md`).

## Cutouts for the 3D layer

`build_page.py --depth` layers images in CSS 3D, so each layer must be the object alone,
with no background around it:

```sh
node scripts/render.js landing/mockups/terminal.html --cutout .term --at 30 --scale 2 --out landing/img/hero.png
node scripts/render.js landing/mockups/code-card.html --cutout .card --scale 2 --out landing/img/panel.png
node scripts/render.js landing/mockups/icon-capsule.html --cutout .icon --out landing/img/badge.png
```

- `--cutout SELECTOR` screenshots only the first matching element, on a transparent
  background. Its outer shadow is dropped (the page draws its own); inset shadows stay.
- `--at SECONDS` calls `setT(SECONDS)` first, so a terminal still shows the typed result.
- The main element in each mockup: `.window`, `.term`, `.phone`, `.card` (code card),
  `.icon`, `.icon-tile`. The wallpaper and glass cards are backdrops, not cutouts.
- Size the element to its content before cutting it out (for a terminal, `height: auto`),
  or the image keeps empty space at the bottom.

## Later: a 3D video stage

A further step, not built here: place each rendered 2D frame on a plane in a three.js
scene, move a virtual camera with depth of field, still driven by the same `t`, and render
those frames to video. `--depth` gives the page live CSS depth; this would give the
same look inside the looping videos. `macro.html` already does a locked-camera version of
it in CSS.
