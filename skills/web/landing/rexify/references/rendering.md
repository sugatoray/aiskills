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

## Later: a 3D stage

A further step, not built here: place each rendered 2D frame on a plane in a three.js
scene, move a virtual camera with depth of field and perspective, still driven by the same
`t`, and render those frames to video. It gives the tilted, focus-pulled shots seen on
launch pages. The virtual-clock contract above is what makes that possible later.
