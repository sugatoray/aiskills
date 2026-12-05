"""Deterministic sRGB palette generation and standalone gallery rendering."""

import argparse
from html import escape
import json
from pathlib import Path
import re
import sys


ASSETS = Path(__file__).resolve().parents[1] / "assets"
PROFILES = {
    # Name, description, lightness endpoints, spacing exponent, chroma multiplier.
    "signature": ("Signature", "Balanced shadows, midtones and tints.", .17, .95, 1.00, 1.00),
    "muted": ("Muted", "Softer swatches with more room for subtle midtones.", .25, .97, .86, .56),
    "vivid": ("Vivid", "Deeper shadows and more saturated midtones.", .13, .92, 1.12, 1.46),
}


def normalize_hex(value):
    match = re.fullmatch(r"#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", value)
    if not match:
        raise argparse.ArgumentTypeError("expected a 3- or 6-digit sRGB hex color")
    digits = match[1].upper()
    return "#" + ("".join(x * 2 for x in digits) if len(digits) == 3 else digits)


def linear_rgb(value):
    rgb = (int(value[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in rgb)


def transform(matrix, channels):
    return tuple(sum(weight * component for weight, component in zip(row, channels))
                 for row in matrix)


def oklab(rgb):
    # Matrices from Björn Ottosson, https://bottosson.github.io/posts/oklab/
    lms = transform(((.4122214708, .5363325363, .0514459929),
                     (.2119034982, .6806995451, .1073969566),
                     (.0883024619, .2817188376, .6299787005)), rgb)
    return transform(((.2104542553, .7936177850, -.0040720468),
                      (1.9779984951, -2.4285922050, .4505937099),
                      (.0259040371, .7827717662, -.8086757660)),
                     tuple(c ** (1 / 3) for c in lms))


def oklab_to_linear(lightness, a, b):
    lms = transform(((1, .3963377774, .2158037573),
                     (1, -.1055613458, -.0638541728),
                     (1, -.0894841775, -1.2914855480)), (lightness, a, b))
    return transform(((4.0767416621, -3.3077115913, .2309699292),
                      (-1.2684380046, 2.6097574011, -.3413193965),
                      (-.0041960863, -.7034186147, 1.7076147010)),
                     tuple(c ** 3 for c in lms))


def gamut_mapped_hex(lightness, a, b):
    rgb = oklab_to_linear(lightness, a, b)
    if not all(0 <= c <= 1 for c in rgb):
        # Reduce chroma at fixed hue and lightness until the result fits sRGB.
        low, high = 0., 1.
        for _ in range(20):
            middle = (low + high) / 2
            candidate = oklab_to_linear(lightness, a * middle, b * middle)
            if all(0 <= c <= 1 for c in candidate):
                low = middle
            else:
                high = middle
        rgb = oklab_to_linear(lightness, a * low, b * low)
    encoded = (12.92 * c if c <= .0031308 else 1.055 * c ** (1 / 2.4) - .055 for c in rgb)
    return "#" + "".join(f"{round(c * 255):02X}" for c in encoded)


def luminance(value):
    return sum(c * weight for c, weight in zip(linear_rgb(value), (.2126, .7152, .0722)))


def swatch(value):
    y = luminance(value)
    black, white = (y + .05) / .05, 1.05 / (y + .05)
    return {
        "hex": value,
        "labelColor": "#000000" if black >= white else "#FFFFFF",
        "contrastRatio": round(max(black, white), 4),
    }


def generate(reference, steps, variants):
    seed_lightness, a, b = oklab(linear_rgb(reference))
    palettes = []
    for variant in variants:
        name, description, start, end, exponent, chroma = PROFILES[variant]
        levels = [start + (end - start) * (i / (steps - 1)) ** exponent for i in range(steps)]
        seed_slot = min(range(steps), key=lambda i: abs(levels[i] - seed_lightness))
        colors = []
        for i, lightness in enumerate(levels):
            if i == seed_slot:
                colors.append(reference)
                continue
            # Taper chroma in deep shadows and near-white tints.
            envelope = min(1, lightness / .48, (1 - lightness) / .40) * chroma
            colors.append(gamut_mapped_hex(lightness, a * envelope, b * envelope))
        palettes.append({
            "id": variant, "name": name, "description": description,
            "swatches": [swatch(value) for value in sorted(colors, key=luminance)],
        })
    return {"schemaVersion": "1.0.0", "mode": "generated", "referenceColor": reference,
            "palettes": palettes}


def examples():
    raw = json.loads((ASSETS / "examples" / "source-palettes.json").read_text(encoding="utf-8"))
    palettes = [{"id": key, "name": name, "description": f"{family} tonal palette.",
                 "swatches": [swatch("#" + hexcode) for hexcode in values.split()]}
                for key, name, family, values in raw["palettes"]]
    return {"schemaVersion": "1.0.0", "mode": "examples", "palettes": palettes,
            "source": {"creator": raw["creator"], "url": raw["url"]}}


def render_html(document):
    links = []
    panels = []
    reference = document.get("referenceColor")
    for palette in document["palettes"]:
        key, name, description = (escape(palette[field]) for field in ("id", "name", "description"))
        links.append(f'<a href="#{key}">{name}</a>')
        swatches = []
        for item in palette["swatches"]:
            value = item["hex"]
            seed = '<span class="seed">Reference</span>' if reference == value else ""
            swatches.append(
                f'<li style="--swatch:{value};--label:{item["labelColor"]}">'
                f'<code>{value}</code>{seed}'
                f'<small>{item["contrastRatio"]:.2f}:1 label contrast</small>'
                f'<button type="button" data-copy="{value}" aria-label="Copy {value}" hidden>Copy</button></li>'
            )
        accent = palette["swatches"][-2]["hex"]
        panels.append(
            f'<section class="panel" id="{key}" style="--accent:{accent}">'
            f'<header><h2 id="heading-{key}">{name}</h2><p>{description}</p></header>'
            f'<ol class="swatches">{"".join(swatches)}</ol></section>'
        )
    title = "Reference gallery" if not reference else f"Palettes for {reference}"
    source = document.get("source")
    credit = (f'<footer>Original palettes by <a href="{escape(source["url"])}">'
              f'{escape(source["creator"])}</a>.</footer>') if source else ""
    embedded = json.dumps(document, ensure_ascii=True).replace("<", "\\u003c")
    template = (ASSETS / "gallery.html").read_text(encoding="utf-8")
    fields = {"TITLE": title, "LINKS": "".join(links), "PANELS": "".join(panels),
              "CREDIT": credit, "DATA": embedded}
    return re.sub(r"@@([A-Z]+)@@", lambda match: fields[match[1]], template)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--create", action="store_true", help="generate from a reference color")
    mode.add_argument("--examples", action="store_true", help="show the ten reference palettes")
    parser.add_argument("--refcolor", type=normalize_hex, help="3- or 6-digit sRGB hex")
    parser.add_argument("--steps", type=int, help="3–12 swatches per palette (default: 6)")
    parser.add_argument("--variants", help="ordered list of signature, muted, vivid (default: all)")
    parser.add_argument("--output", "-o", choices=("html", "json"), help="format (default: html)")
    parser.add_argument("--json", action="store_true", help="alias for --output=json")
    parser.add_argument("--file", type=Path, help="output path (default: stdout)")
    args = parser.parse_args(argv)
    if args.json and args.output == "html":
        parser.error("--json conflicts with --output=html")
    if args.examples:
        if any(value is not None for value in (args.refcolor, args.steps, args.variants)):
            parser.error("--refcolor, --steps and --variants require --create")
        document = examples()
    else:
        if args.refcolor is None:
            parser.error("--create requires --refcolor")
        steps = 6 if args.steps is None else args.steps
        if not 3 <= steps <= 12:
            parser.error("--steps must be between 3 and 12")
        variants = list(PROFILES) if args.variants is None else [v.strip() for v in args.variants.split(",")]
        if any(v not in PROFILES for v in variants) or len(set(variants)) != len(variants):
            parser.error("--variants requires a unique list from signature, muted, vivid")
        document = generate(args.refcolor, steps, variants)
    output = (json.dumps(document, indent=2, ensure_ascii=False) + "\n"
              if args.json or args.output == "json" else render_html(document))
    if args.file is None:
        sys.stdout.write(output)
    else:
        try:
            with args.file.open("x", encoding="utf-8", newline="\n") as handle:
                handle.write(output)
        except OSError as error:
            parser.exit(1, f"color-guru: {error}\n")


if __name__ == "__main__":
    main()
