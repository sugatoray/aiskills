# copy.json

One JSON file holds every word and image path on the page. `build_page.py` renders it with
the template; nothing else is needed. See `../assets/examples/copy.example.json` for a full,
fictional example.

## Required

- `name`: the project name.
- `hero.headline`: eight words or fewer.
- `hero.primary`: `{"label", "href"}`, usually `{"label": "Install", "href": "#install"}`.

## Top level

| Key | Type | Notes |
| --- | --- | --- |
| `name` | string | Used in the title, nav and alt text. |
| `tagline` | string | Page title is `Name: tagline`; also the meta description when `hero.lead` is absent. |
| `theme` | object | `accent`, `accent_text`, `background`, each a hex colour. Bad values stop the build. |
| `og_image` | string | Social card image; defaults to the hero image. |

## Shapes used throughout

- Link: `{"label": "Docs", "href": "https://..."}`.
- Image: `{"src": "img/hero.png", "alt": "What the image shows"}`. Use `"alt": ""` only for
  pure decoration (backdrops, capsules). `src` paths are relative to the output folder.
- Media tile (intro): an image plus an optional `"video": "video/name.mp4"`; the image is the poster.
- Shot size: any product shot (`hero.image`, `intro.media`, `walkthrough.media`,
  `walkthrough.diagram`, `callout.image`, `fullbleed.image`, showcase images) may carry
  `text_px`, the smallest text in its mockup in CSS pixels (default 16), and `design_width`,
  the mockup's CSS width (default: a video's own width, or half a still's pixels, as
  `render.js --scale 2` makes them). `review.js` uses both to fail a shot whose text would
  read below 11 pixels at a laptop width: `{"src": "img/flow.png", "video": "video/flow.mp4",
  "text_px": 15, "design_width": 1600, "alt": "..."}`.
- Light version: on a panels page with the dark/light switch, `hero.image`,
  `walkthrough.media`, `callout.image` and `fullbleed.image` may carry `light` (a still of
  the same shot in light colours, `render.js --mode light`) and, beside a `video`,
  `light_video`; light mode shows them in place of the dark ones. The lint checks both
  files and asks for `light_video` when a shot with a video has a `light` still. Only the
  built mode's video loads with the page; the other's waits in `data-src` until the switch
  shows it (`panels.md`, The switch).
- Claim: `{"title", "body", "source"}` where `source` is a repo-relative file, with no
  line numbers. Claims live in `features.items`, `walkthrough.steps`, `showcase.items`,
  `grid.highlights` and `grid.items`.

## Two-tone headings

`hero.headline_dim` and a section's `title_dim` add a second phrase after the headline or
title, set in the muted colour: `"headline": "Meet Tidewatch."` with `"headline_dim": "Logs,
minus the noise."`. The first phrase names the thing, the dim one says what it is. Sections
that take `title_dim`: `intro`, `features`, `walkthrough`, `platforms`, `grid`. The lint
counts both parts of the hero headline against the eight-word limit.

## Sections

- `nav`: `logo` (image), `links` (links), `button` (link).
- `hero`: `headline`, `headline_dim`, `lead`, `primary`, `secondary`, `platforms` (list of `{"label", "href"?}`),
  `backdrop`, `image`, `device` (images). With `--depth` only: `panel` (a second window that
  floats in front, lower left) and `badge` (a small icon tile, upper right), both cutouts.
  With `--layout panels`: `icon` (the app icon above the headline; the `cta.icon` stands
  in when it is missing), `device` gets a pane of its own (a phone or an icon tile; `--mobile=false` leaves it out), and
  `image` may carry a `video`, played on the stage with `src` as its poster. `backdrop` may
  carry `light`, a version of the wallpaper for light mode (`"light": "img/wallpaper-light.png"`);
  each mode then shows its own, and the lint checks that file too.
- `intro`: `title`, `body`, `media` (media tiles). `"relay": true` makes two video tiles take
  turns instead of moving side by side: each plays once, then hands over, and a bridge
  between them names the steps (each tile's `"step"`, e.g. "You type", "aiskills does"),
  lighting the one playing and dimming the resting tile, which shows its poster. Put the
  cause first and the effect second. With reduced motion nothing plays. The lint asks for
  exactly two tiles, each with a `video` and a `step`.
- `features`: `title`, `lead`, `items` (claims), `link`.
- `walkthrough`: `id`, `title`, `lead`, `steps` (claims with `code` instead of `body`),
  `diagram` (image), `media` (a media tile: an image with an optional `video`), `links`. On
  a panels page `walkthrough.media` sits beside the steps at laptop widths: put the terminal
  that runs the steps there, not in the hero or intro too.
- `fullbleed`: `image` (an image, which may carry a `video` like a media tile: a macro-shot
  loop with its still as the poster), and with `--depth` an optional `deck`: exactly three images
  (left, centre, right) fanned in space. Without `--depth` a deck shows its centre image,
  so `image` may be left out when there is a deck.
  `image.focus` (two percentages, across then down, e.g. `"88% 50%"`) says which part of
  the shot to keep where the panel crops it: on a phone, or a short screen. Without it a
  panels page keeps the part 30% across, which suits a macro shot; set it for a wide
  screenshot whose words sit at one side.
- `platforms`: `title`, `lead`, `groups` (`{"title", "items": [{"label", "href"?}]}`), `image`.
- `callout`: `lead`, `body`, `link`, `image`.
- `showcase`: `items` (claims with `image`), `capsule` (image).
- `grid`: `title`, `lead`, `highlights` (claims), `items` (claims).
- `cta`: `title`, `icon` (image). Its buttons repeat the hero's.
- `footer`: `maker`, `copyright`, `links`. When the copyright already names the maker, the
  maker is not printed again.

## The lint

`build_page.py --strict` exits 1 when it finds any of these:

- a hero headline over eight words (with `headline_dim` counted in);
- a body or lead over sixty words (it says how many);
- a filler word such as seamless, blazing, robust or leverage;
- a claim with no `source`, a source that isn't in the repo (with `--repo`), or a source
  with a line number;
- an image path that doesn't exist in the output folder, or an image without `alt`;
- a product shot (image or video) shown twice, in two sections; icons may repeat.
