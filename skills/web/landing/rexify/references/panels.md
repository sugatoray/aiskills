# The panel layout (`--layout panels`)

`build_page.py --layout panels` builds the same sections as a light page of rounded panels.
It writes `panels.css` next to `index.html`, links it after `styles.css` and puts
`class="panels"` on `<body>`. A later build with the default layout (`stack`) removes it.

It gets its depth from imagery, not from CSS 3D: a macro loop in a dark panel and the icon
as a thick glossy tile. So it does not take `--depth`; asking for both stops the build.

## What changes

| Where | Stack (default) | Panels |
| --- | --- | --- |
| Page | Dark, sections stacked down a column. | White, every section a panel with a 14px radius and a 6px gutter. |
| Hero | Centred headline over the product shot. | Three panes: a pitch (icon, headline, lead, buttons) at the bottom left; a stage with the backdrop and the shot cropped off its right edge, or its video; an aside with `hero.device` (a phone, or the icon tile). Without a device, two panes. |
| Intro, walkthrough, fullbleed | On the dark page. | Dark panels on the light page: the product sits on near-black. |
| Features, highlights | Cards. | Quiet columns on the panel, not cards inside a card. |
| Grid details | Two columns with rules. | Centred, in fours, or in threes when the count divides by three, under a hairline. |
| Callout | Text beside the image. | Two panels: the copy, and the art on a dark panel. |
| Showcase | Alternating rows. | Two-up panels, picture above and words below. |
| CTA | Centred block. | One row: icon, title, buttons. |
| Buttons | Accent fill. | An ink pill and a grey pill; the accent stays for links and focus. |

Headings are quiet (weight 500, small sizes); the muted continuation (`headline_dim`,
`title_dim`) carries the second half of each line. `theme.background` is not used, since
the page is light; `theme.accent` still sets links and focus, so pick an accent that reads
on white.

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
- A light backdrop suits a light page: recolour `wallpaper.html` to soft pastels.

## Images

- Stage: the terminal or window as a cutout (`--cutout .term`), so it sits on the backdrop.
- Aside: a phone, or the icon tile (`icon-tile.html --cutout .icon-tile`).
- Fullbleed: a macro loop (`macro.html`), which tells a short story on a locked camera.
- Nav and cta: the glossy icon capsule (`icon-capsule.html --cutout .icon`).

## Small screens

Below 1100 pixels the pitch and stage sit side by side with the aside below; below 760 the
panels stack in one column, the stage crops the shot larger, and the full-bleed loop crops
to a taller frame on its focus band instead of shrinking until its text can't be read.
