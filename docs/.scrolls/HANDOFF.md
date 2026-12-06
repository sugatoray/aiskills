# HANDOFF.md — Change of Guard

## Current state

- `master` includes [#320](https://github.com/sugatoray/aiskills/pull/320) (`d880574`) and [#329](https://github.com/sugatoray/aiskills/pull/329) (`01b9446`).
- `feat/web-rexify` adds `rexify` in the `web/landing` subgroup (same `web/` subgroup layout as #349), in PR [#351](https://github.com/sugatoray/aiskills/pull/351); it now has `--depth` (an optional CSS 3D layer: layered hero cutouts, a fanned `fullbleed.deck`, an angled callout, tilting cards; `render.js --cutout/--at` make the layers), hero focus blur, a `macro.html` close-up mockup (focus band, seamless loop; `fullbleed.image.video`), and two-tone `headline_dim`/`title_dim`, all modelled on what the superlogical.com/rex reference does with rendered imagery. All 97 rexify tests (Chromium ones included) and all 524 package tests pass; see ROOT-21.
- npm 1.6.0 is prepared in [#344](https://github.com/sugatoray/aiskills/pull/344), on `codex/aiskills-1.6.0`. It is not yet published or tagged; package release details and remaining checks are in `src/packages/aiskills/docs/.scrolls/HANDOFF.md`.
