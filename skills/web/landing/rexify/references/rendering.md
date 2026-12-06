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

`macro.html` is a close-up: the project's screen laid flat, seen at a low angle, sharp in a
band of focus and soft in front of and behind it, with the camera drifting slowly.

- Fill its `<template data-fill="plane">` with the project's own screen. It is written once
  and cloned into a blurred copy and a sharp copy masked to the focus band.
- `window.LOOP_SECONDS` is one seamless loop (8 seconds): the frame at that time matches
  the frame at 0, so `--loop --duration 8` repeats without a jump.
- `--at 2` gives a still for the poster or for a page without video.
- Use it as `fullbleed.image`, with `video` for the loop.

```sh
node scripts/render.js landing/mockups/macro.html --loop --duration 8 --fps 24 --out-dir landing/video
node scripts/render.js landing/mockups/macro.html --at 2 --scale 2 --out landing/img/macro.png
```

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
  `.icon`. The wallpaper and glass cards are backdrops, not cutouts.
- Size the element to its content before cutting it out (for a terminal, `height: auto`),
  or the image keeps empty space at the bottom.

## Later: a 3D video stage

A further step, not built here: place each rendered 2D frame on a plane in a three.js
scene, move a virtual camera with depth of field, still driven by the same `t`, and render
those frames to video. `--depth` gives the page live CSS depth; this would give the
same look inside the looping videos. `macro.html` already does a fixed-angle version of it
in CSS.
