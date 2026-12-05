# Color Guru

Create dark-to-light palettes around a single color. The default gallery shows
three variations and marks the exact reference swatch in each one.

```text
/color-guru --create --refcolor=#2879D0
/color-guru --create --refcolor=8246C6 --steps=9 --variants=muted,vivid --json
/color-guru --examples
/color-guru --examples --output=json
```

| Flag | What it does |
| --- | --- |
| `--steps=3…12` | Change the swatch count from the default of six. |
| `--variants=signature,muted,vivid` | Select or reorder the variations. All three are shown by default. |
| `--output=html\|json`, `-o` | Choose the file format. HTML is the default. |
| `--json` | Short form of `--output=json`. |
| `--help` | Show syntax and options. |

The [example gallery](assets/examples/color_guru_examples.html) recreates the
ten palettes as interactive swatches with the original names, hex values, and
credit to [@uiuxaadi's Instagram post](https://www.instagram.com/p/DgczdayGCt4/).
Save or open the HTML in a browser to use the tabs. **Show all palettes** switches
to a stacked view. With JavaScript disabled, every palette is visible and the
navigation works as a set of links.

The Python CLI runs offline with Python 3.9+ and has no runtime dependencies.
Omit `--file` to write to stdout. Generated variants adjust lightness and chroma
in [Oklab](https://bottosson.github.io/posts/oklab/) before mapping to sRGB.
For gray inputs, variations differ in tonal spacing. For out-of-gamut colors,
chroma is reduced. The exact input can appear at either end of the ramp.
Contrast ratios apply to each swatch label and use the
[WCAG relative luminance contrast formula](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html).

The [JSON Schema](references/palette.schema.json) uses Draft 2020-12. Both
outputs carry `schemaVersion`, `mode`, and `palettes`. Generated results include
`referenceColor`, while example results include `source`. Each palette has an
ID, name, description, and swatches with `hex`, `labelColor`, and `contrastRatio`.
The generator and tests enforce invariants across fields, such as the presence
of the reference color in every generated palette and the calculated contrast.

Possible additions include `--harmony=analogous|complementary` for multi-hue
palettes, `--output=css|tokens` for design system exports, and
`--contrast=<foreground>,<background>` to check a specific text/background pair.
