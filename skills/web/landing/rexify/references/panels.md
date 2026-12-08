# The panel layout (`--layout panels`)

`build_page.py --layout panels` builds the same sections as a page of rounded panels.
It writes `panels.css` next to `index.html`, links it after `styles.css` and puts
`class="panels"` on `<body>`. A later build with the default layout (`stack`) removes it.

## Dark or light

Panels are dark by default: a near-black page, copy panels a step lighter, and product
panels a step deeper with a hairline edge. `--mode light` adds `panels--light` to
`<body>`: a white page with light grey copy panels and ink buttons, while the product
panels stay dark. `--mode light` needs `--layout panels`; the stacked page is always dark.

```sh
python3 scripts/build_page.py landing/copy.json --out landing --layout panels               # dark
python3 scripts/build_page.py landing/copy.json --out landing --layout panels --mode light  # light
```

### The switch

A panels page carries a dark/light switch in the nav: a quiet icon (no fill until hovered,
so it never competes with the primary button), a sun on the dark page and a moon on the light one. The mode you build is what a first-time visitor
sees; a visitor who flips it keeps their choice (in `localStorage`) on the next visit. A
small inline script at the top of `<body>` applies a saved choice before anything is
drawn, so the page never flashes the other mode. It also updates `theme-color`. The
button has one label, "Light mode", and `aria-pressed` tells assistive tech which mode is
on. The page does not follow the system setting: the built mode stays the default.
`--no-switch` leaves the button and the script out.

Because a visitor can flip the page, give the hero backdrop a light version
(`hero.backdrop.light`): the dark wallpaper shows on the dark page and a pastel one on the
light page, and the one not shown is lazy-loaded. Product shots can stay as they are: the
intro, the full-bleed shot and the showcase capsule stay dark in both modes. The
walkthrough is words and commands, so in light mode it is a light panel, not a dark slab.

A product shot can have a light version too (`light` and `light_video` in
`copy-format.md`). Only the built mode's videos load with the page: the other mode's keep
their addresses in `data-src` and `data-poster`, so nothing of them is fetched until a
visitor flips the switch. The switch script then sets `src`, loads and plays the shown
videos and pauses the hidden ones. A visitor whose saved choice differs from the built mode
gets the swap when the page has been read: the built mode's videos give up their `src`
before they play, though the browser may already have asked for their first bytes.

Pick images to suit: the dark wallpaper behind the hero on a dark page, a pastel one on a
light page. Pick an accent that reads on the page: a bright one on dark, a deeper one on
white.

It gets its depth from imagery, not from CSS 3D: a macro loop in a dark panel and the icon
as a thick glossy tile. So it does not take `--depth`; asking for both stops the build.

## What changes

| Where | Stack (default) | Panels |
| --- | --- | --- |
| Page | Dark, sections stacked down a column. | Near-black (or white with `--mode light`), every section a panel with a 14px radius and a 6px gutter. |
| Hero | Centred headline over the product shot. | Three panes: a pitch (icon, headline, lead, buttons) at the bottom left; a stage with the backdrop and the shot cropped off its right edge, or its video; an aside with `hero.device` (a phone, or the icon tile). Without a device, or with `--mobile=false`, two panes. |
| Intro, walkthrough, fullbleed | On the dark page. | Product panels: near-black in both modes, a step deeper than the copy panels. |
| Features, highlights | Cards. | Quiet columns on the panel, not cards inside a card. |
| Grid details | Two columns with rules. | Centred, in fours, or in threes when the count divides by three, under a hairline. |
| Callout | Text beside the image. | Two panels: the copy, and the art on a dark panel. |
| Showcase | Alternating rows. | Two-up panels, picture above and words below. |
| CTA | Centred block. | One row: icon, title, buttons. |
| Buttons | Accent fill. | A pill in the text colour and a quiet grey one; the accent stays for links and focus. |

Headings are quiet (weight 500, small sizes); the muted continuation (`headline_dim`,
`title_dim`) carries the second half of each line. `theme.background` is not used, since
the mode sets the page colour; `theme.accent` still sets links and focus.

## Copy

```json
"hero": {
  "icon": {"src": "img/icon.png", "alt": "Tidewatch icon"},
  "backdrop": {"src": "img/wallpaper.png", "alt": ""},
  "image": {"src": "img/hero.png", "alt": "...", "video": "video/hero.mp4"},
  "device": {"src": "img/tile.png", "alt": "The Tidewatch icon as a glossy tile"}
}
```

- `hero.icon` is optional; `cta.icon` stands in when it is missing.
- `hero.image.video` plays on the stage, with `src` as its poster.
- A dark backdrop suits the dark page; for `--mode light`, recolour `wallpaper.html` to
  soft pastels.

## Images

- Stage: the terminal or window as a cutout (`--cutout .term`), so it sits on the backdrop.
- Aside: a phone, or the icon tile (`icon-tile.html --cutout .icon-tile`).
- Fullbleed: a macro loop (`macro.html`), which tells a short story on a locked camera.
- Nav and cta: the glossy icon capsule (`icon-capsule.html --cutout .icon`).

## On a laptop

At 1280 pixels and up, the page is held to reading size:

- **The wide hero.** With no device (`--mobile=false`, or no `hero.device`) the pitch is a
  row: a large headline in two lines on the left, the lead, one row of buttons and the
  platforms on the right. Below it a full-width stage shows the shot whole, not cropped, so
  a mockup's text reads. The stage never grows past the window below the nav: on a wide or
  short screen the shot is held to the window's height and centred, and it is never shown
  larger than its own pixels (render it at `--scale 2`). The pitch leaves out its icon when the nav already shows the logo.
- **Split sections.** Features and details put the title on the left and the content on
  the right, instead of one column of copy across the panel; the details share the
  highlights' alignment.
- **The walkthrough's shot.** `walkthrough.media` (a terminal that runs the steps) sits
  beside the steps; code boxes are sized for commands, at most 640 pixels.
- **Titles lead.** Section titles are a size step above their leads, which are muted.
- **The full-bleed shot** stays within 62% of the window's height.
- `review.js` fails a shot whose text would read below 11 pixels (`text_px`,
  `design_width` in `copy-format.md`), and the lint flags a shot shown twice.

## Small screens

Below 1100 pixels the pitch and stage sit side by side with the aside below; below 760 the
panels stack in one column, the stage crops the shot larger, and the full-bleed loop crops
to a taller frame on its focus band instead of shrinking until its text can't be read.
