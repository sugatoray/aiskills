---
name: color-guru
description: "Generate tonal color palettes from a reference hex color, or browse ten credited examples. Use when the user invokes /color-guru to get a standalone HTML palette gallery or versioned JSON with swatches and label contrast."
license: MIT
compatibility: "Python 3.9+ (standard library only). HTML tabs require a modern browser with JavaScript; the palette list works without JavaScript."
disable-model-invocation: true
metadata:
  name: color-guru
  type: skill
  author: sugatoray
  version: "1.0.0"
  source_url: "https://github.com/sugatoray/aiskills/tree/master/skills/colors/color-guru"
---

# Color Guru

Use [scripts/color_guru.py](scripts/color_guru.py) to produce the actual file.
The script keeps the supplied reference color in every generated ramp.

| Invocation or option | Behavior |
| --- | --- |
| `--create --refcolor=<hex>` | Generate tonal ramps around a 3- or 6-digit sRGB hex color. The leading hash is optional. |
| `--examples` | Show the ten original named palettes with all 60 source hex values and creator credit. |
| `--steps=<3–12>` | Change the number of swatches in each generated ramp. Defaults to six. |
| `--variants=<list>` | Choose an ordered, comma-separated list from `signature,muted,vivid`. Defaults to all three. |
| `--output=html` | Default. Return a standalone gallery with palette tabs, swatch copy, JSON download, and a stacked view. |
| `--output=json`, `--json` | Return a JSON file matching [palette.schema.json](references/palette.schema.json). `-o` is shorthand for `--output`. |
| `--help` | Show usage and supported flags. |

Choose exactly one of `--create` and `--examples`. If the command is bare,
show usage. If creation lacks a reference color, ask for it. Surface invalid
flags or colors explicitly. Quote shell arguments containing a leading hash.

```sh
python3 <skill-dir>/scripts/color_guru.py --create '--refcolor=#2879D0' --file <output-dir>/color_guru.html
python3 <skill-dir>/scripts/color_guru.py --examples --json --file <output-dir>/color_guru_examples.json
```

Use a fresh file path outside the installed skill for generated output. For
`--examples` in HTML, you may deliver the bundled gallery directly. Open the
gallery preview if supported and attach or link the actual file. For JSON,
deliver the file or a raw JSON response when requested inline. Describe contrast
as the ratio for the displayed black or white label against the flat swatch.
