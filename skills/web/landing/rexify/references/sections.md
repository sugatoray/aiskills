# Sections

The page is a fixed sequence of sections. `build_page.py` renders them in this order and
skips any optional section whose key is missing from `copy.json`. Nav, hero, cta and
footer always render.

| # | Section | Always | What it is for | Typical images |
| --- | --- | --- | --- | --- |
| 1 | `nav` | yes | Name (or logo), two or three links, one button. | logo |
| 2 | `hero` | yes | Headline, one-line lead, primary and secondary buttons, platform badges, the big product shot. | wallpaper backdrop, window or terminal, optional phone |
| 3 | `intro` | | The one idea of the product in a short paragraph, with two media tiles. | window, terminal loop |
| 4 | `features` | | Two to four features, each a title and one or two sentences. | none |
| 5 | `walkthrough` | | Numbered steps with real commands: install, first use, next use. Give it `id: "install"` when the buttons link to `#install`. | flow diagram |
| 6 | `fullbleed` | | One wide image or loop that breaks the column; with `--depth`, a deck of three fanned images. | macro shot loop, wallpaper with a window; cutouts |
| 7 | `platforms` | | Where it runs, grouped (builds, requirements, editors). | devices |
| 8 | `callout` | | A short aside: licence, size, philosophy, with one link. | code card |
| 9 | `showcase` | | Two image-led feature rows. | glass cards, screenshots |
| 10 | `grid` | | Two highlights and a grid of small details (up to six). | none |
| 11 | `cta` | yes | Title and the hero's buttons again, with the icon. | icon capsule |
| 12 | `footer` | yes | Maker, copyright, links. | none |

## Choosing

- A small library: nav, hero, intro, features, walkthrough, callout, cta, footer.
- A CLI: add `platforms` when CI builds for several systems, and a terminal loop in intro.
- A desktop or mobile app: add `fullbleed` and `showcase`, and twin its real UI.
- Leave a section out rather than fill it with thin or invented claims.

## Anchors

The primary button usually points at `#install`. Set `walkthrough.id` to `install` so the
link lands on the steps. The nav button is set separately in `nav.button`.

## With `--depth`

The same sections, with depth: the hero becomes a tilted rig of layered cutouts, a
`fullbleed.deck` fans three images, the callout image stands at an angle, and cards, steps,
intro tiles and the closing icon gain hover depth. See `depth.md`.

## With `--layout panels`

The same sections, each a rounded panel (dark by default, `--mode light` for a white
page): the hero splits into a pitch, a stage and an aside; intro, walkthrough and
fullbleed become deeper product panels; the callout and showcase
become two-up pairs; the grid centres its details; the cta becomes one row. See `panels.md`.
