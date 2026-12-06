# The 3D layer (`--depth`)

`build_page.py --depth` adds perspective and motion to the same page. It writes
`depth.css` and `depth.js` next to `index.html`, links them, and puts `class="depth"` on
`<body>`. Without the flag none of this is written, and a later flat build removes the
two files.

## What changes

| Where | Flat page | With `--depth` |
| --- | --- | --- |
| Hero | One screenshot on a backdrop. | A rig of cutouts at different depths: `hero.image` in the middle, `hero.panel` floating in front at lower left, `hero.badge` higher still at upper right. The rig starts tilted back (about 26 degrees) and stands up flat as the visitor scrolls the first 70% of a screen. While it is tilted, the main window is in focus at its near edge and blurs toward the far edge (a blurred twin shows through a fading mask); the blur clears as it stands up. |
| `fullbleed` | `image` across the page. | With a `deck` of three images: they fan out in space as the section scrolls in, the centre one forward, the sides turned toward it. |
| Callout | The image beside the text. | The image stands at an angle on a glowing plate and turns toward the reader as it scrolls in. |
| Intro tiles | Flat. | Lean in toward each other; straighten on hover. |
| Cards | Flat. | Tilt toward the pointer, with a soft glare that follows it. |
| Walkthrough | Flat. | Each command lifts toward the reader on hover. |
| CTA icon | Flat. | Floats as a tilted tile; faces the reader on hover. |

Glows use the theme's `accent`, so the depth follows the project's colour.

## Copy

```json
"hero": {
  "image": {"src": "img/hero.png", "alt": "The CLI installing its first package"},
  "panel": {"src": "img/panel.png", "alt": "Install examples from the README"},
  "badge": {"src": "img/badge.png", "alt": ""}
},
"fullbleed": {
  "deck": [
    {"src": "img/cards.png", "alt": "..."},
    {"src": "img/hero.png", "alt": "..."},
    {"src": "img/panel.png", "alt": "..."}
  ]
}
```

- `panel` and `badge` are optional and only appear with `--depth`. The badge is usually
  decoration (`"alt": ""`).
- A `deck` has exactly three images, left, centre and right; anything else stops the build.
  Without `--depth` the deck's centre image is shown flat, so `fullbleed.image` can be left
  out.
- The lint checks these images like any other: they must exist and have `alt`.

## Images: cut out, not framed

Layers float over each other, so each must be the object alone on a transparent
background, not a screenshot with a backdrop around it. Render them with `--cutout`
(see `rendering.md`):

- hero: the terminal or window (`--cutout .term --at 30`, or `--cutout .window`);
- panel: a code card (`--cutout .card`) or a second window;
- badge: the icon capsule (`--cutout .icon`).

A deck takes either cutouts or framed images; framed ones look like screens on a wall.

## Motion and access

- `depth.js` sets `--p` (scroll progress, 0 to 1) on each `[data-depth]` element in one
  `requestAnimationFrame` per scroll, and `--mx`/`--my` on cards under a fine pointer. It
  loads nothing and needs no library.
- With `prefers-reduced-motion`, the page keeps a still, gentle tilt and nothing moves.
- Below 760 pixels wide, the hero lies flat: no tilt and no focus blur, because a wide
  screenshot shrunk onto a 3D plane loses its smoothing and its text breaks up on phones.
  The callout art lies flat too. The panel and badge tuck in, and the deck's side images
  fade back so they don't crowd the centre.
- `review.js` fails on script errors, so a broken `depth.js` shows up in the review.

## Check it

Scroll the page in a browser, or take screenshots at a few scroll positions: the hero at
the top (tilted), half a screen down (standing up), the deck and callout in view. The
three review screenshots are full-page captures from the top, so they show the hero tilted.
