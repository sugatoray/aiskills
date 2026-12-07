#!/usr/bin/env python3
"""Assemble the landing page from a copy file and the bundled template.

Usage:
    python3 build_page.py copy.json --out landing/ [--repo PATH] [--strict] [--depth]
                          [--layout stack|panels] [--mode dark|light]

Writes landing/index.html and landing/styles.css, then lints the copy: headline
length, block length, filler words, claims without a `source` in the repo,
missing images and missing alt text. Problems are printed; with --strict the
exit code is 1 when there are any. Images are not made here: render the mockups
into landing/img/ with render.js first (or after, then build again).

--depth adds the 3D layer: depth.css and depth.js are written beside the page, the
hero becomes a tilted rig of layered cutouts (hero.image, hero.panel, hero.badge),
fullbleed.deck fans three images, and the callout art stands at an angle. Without
it the page is flat; panel and badge are left out and a deck shows its centre image.

--layout panels writes panels.css beside the page: a page of rounded panels with a
three-pane hero (pitch, stage, and hero.device on its own pane), dark tone panels for the
intro, walkthrough and full-bleed shot, and a closing row. It gets its depth from images
and video (a macro shot, an icon tile), so it does not take --depth. The default, stack,
is the dark page of stacked sections. Panels are dark by default; --mode light gives a
white page with light panels (the product panels stay dark).

The copy format is in references/copy-format.md; a full example is
assets/examples/copy.example.json. Standard library only.
"""
import argparse
import copy as copymod
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import interview  # noqa: E402
import record  # noqa: E402

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_DIR = os.path.join(SKILL, "assets", "template")

SECTION_ORDER = [
    "nav", "hero", "intro", "features", "walkthrough", "fullbleed",
    "platforms", "callout", "showcase", "grid", "cta", "footer",
]
ALWAYS = {"nav", "hero", "cta", "footer"}
CLAIM_LISTS = [("features", "items"), ("walkthrough", "steps"), ("showcase", "items"),
               ("grid", "highlights"), ("grid", "items")]
TEXT_KEYS = ("body", "lead")
MAX_HEADLINE_WORDS = 8
MAX_BLOCK_WORDS = 60
BANNED = ("seamless", "seamlessly", "blazing", "revolutionary", "cutting-edge", "game-changing",
          "game changer", "next-generation", "next-gen", "world-class", "best-in-class",
          "supercharge", "unleash", "effortless", "effortlessly", "robust", "leverage")
HEX_COLOUR = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
THEME_VARS = {"accent": "--accent", "accent_text": "--accent-ink", "background": "--bg"}
DEPTH_FILES = ("depth.css", "depth.js")
LAYOUTS = ("stack", "panels")
PANELS_FILES = ("panels.css",)
MODES = ("dark", "light")


# ---------------------------------------------------------------- template --
TAG = re.compile(r"\{\{\{\s*([\w.]+)\s*\}\}\}|\{\{([#^/]?)\s*([\w.]+)\s*\}\}")


def lookup(stack, key):
    if key == ".":
        return stack[-1]
    parts = key.split(".")
    for ctx in reversed(stack):
        if isinstance(ctx, dict) and parts[0] in ctx:
            val = ctx[parts[0]]
            for p in parts[1:]:
                val = val.get(p) if isinstance(val, dict) else None
            return val
    return None


def to_text(val):
    if val is None or val is False:
        return ""
    return str(val)


def find_close(tpl, name, start):
    """Index of the matching {{/name}} and the end of that tag."""
    depth = 1
    for m in TAG.finditer(tpl, start):
        if m.group(3) != name:
            continue
        if m.group(2) in "#^" and m.group(2):
            depth += 1
        elif m.group(2) == "/":
            depth -= 1
            if depth == 0:
                return m.start(), m.end()
    raise ValueError(f"template: no closing tag for {{{{#{name}}}}}")


def render(tpl, stack):
    out, pos = [], 0
    while True:
        m = TAG.search(tpl, pos)
        if not m:
            out.append(tpl[pos:])
            return "".join(out)
        out.append(tpl[pos:m.start()])
        raw_key, kind, key = m.group(1), m.group(2), m.group(3)
        if raw_key:
            out.append(to_text(lookup(stack, raw_key)))
            pos = m.end()
        elif kind in ("#", "^"):
            close_start, close_end = find_close(tpl, key, m.end())
            inner = tpl[m.end():close_start]
            val = lookup(stack, key)
            if kind == "^":
                if not val:
                    out.append(render(inner, stack))
            elif isinstance(val, list):
                for item in val:
                    out.append(render(inner, stack + [item]))
            elif val:
                out.append(render(inner, stack + [val]))
            pos = close_end
        elif kind == "/":
            raise ValueError(f"template: stray closing tag {{{{/{key}}}}}")
        else:
            out.append(html.escape(to_text(lookup(stack, key)), quote=True))
            pos = m.end()


def render_template(tpl, ctx):
    """Tiny Mustache: {{x}} escaped, {{{x}}} raw, {{#x}}..{{/x}} loop/if, {{^x}}..{{/x}} if-not."""
    return render(tpl, [ctx])


# ------------------------------------------------------------------- build --
def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def require(copy):
    hero = copy.get("hero") or {}
    missing = []
    if not copy.get("name"):
        missing.append("name")
    if not hero.get("headline"):
        missing.append("hero.headline")
    primary = hero.get("primary") or {}
    if not (primary.get("label") and primary.get("href")):
        missing.append("hero.primary (label and href)")
    if missing:
        raise ValueError("copy is missing: " + ", ".join(missing))


def theme_css(theme):
    lines = []
    for key, value in (theme or {}).items():
        if key not in THEME_VARS:
            raise ValueError(f"theme.{key}: unknown setting (use {', '.join(THEME_VARS)})")
        if not isinstance(value, str) or not HEX_COLOUR.match(value):
            raise ValueError(f"theme.{key}: use a hex colour such as #6ee7b7")
        lines.append(f"  {THEME_VARS[key]}: {value};")
    return ":root {\n" + "\n".join(lines) + "\n}\n" if lines else ""


def fullbleed_context(fullbleed, depth):
    """Pick the deck (with --depth) or one flat image, and check the deck's shape."""
    fb = dict(fullbleed)
    deck = fb.get("deck")
    if deck is not None:
        if not (isinstance(deck, list) and len(deck) == 3 and all(isinstance(d, dict) and d.get("src") for d in deck)):
            raise ValueError("fullbleed.deck: give exactly three images (left, centre, right), each with src and alt")
        fb["deck_l"], fb["deck_c"], fb["deck_r"] = deck
    fb["use_deck"] = bool(depth and deck)
    fb["flat"] = fb.get("image") or (deck[1] if deck else None)
    if not (fb["use_deck"] or fb["flat"]):
        raise ValueError("fullbleed: give an image or a deck of three")
    return fb


SHOT_PATHS = [("hero", "image"), ("intro", "media"), ("walkthrough", "media"), ("walkthrough", "diagram"),
              ("callout", "image"), ("fullbleed", "image"), ("fullbleed", "deck"), ("showcase", "items")]


def shots(copy):
    """(path, image) for every product shot: the pictures a visitor reads, not icons or
    backdrops."""
    for section, key in SHOT_PATHS:
        value = (copy.get(section) or {}).get(key) if isinstance(copy.get(section), dict) else None
        items = value if isinstance(value, list) else [value]
        for i, item in enumerate(items):
            where = f"{section}.{key}" + (f"[{i}]" if isinstance(value, list) else "")
            if isinstance(item, dict) and key == "items":
                item, where = item.get("image"), where + ".image"
            flat = (copy.get("fullbleed") or {}).get("image") if key == "deck" else None
            if isinstance(item, dict) and item.get("src") and not (flat and flat.get("src") == item["src"]):
                yield where, item  # (a deck's centre may be the flat image itself)


def shot_context(img, light=False):
    """A shot's design size for review.js: the mockup's smallest text (text_px) and its CSS
    width (design_width). Empty keys, so a missing one never falls through to an outer key.
    A shot with a light version loads only the built mode's video: the other mode's keeps
    its addresses in data-src and data-poster until the switch shows it."""
    img.setdefault("text_px", "")
    img.setdefault("design_width", "")
    # a light version, swapped in by the page's light mode; its own keys, since "light"
    # would also match the page-wide light flag when the shot has none
    img["light_src"] = img.get("light") or ""
    img["light_video_src"] = img.get("light_video") or ""
    defer_dark = bool(img["light_src"]) and light
    defer_light = bool(img["light_src"]) and not light
    img["dark_load"], img["dark_poster"] = ("data-src", "data-poster") if defer_dark else ("src", "poster")
    img["light_load"], img["light_poster"] = ("data-src", "data-poster") if defer_light else ("src", "poster")


def context(copy, depth=False, layout="stack", mode="dark", switch=True, mobile=True):
    ctx = copymod.deepcopy(copy)
    if not mobile:
        (ctx.get("hero") or {}).pop("device", None)
    ctx["depth"] = bool(depth)
    ctx["panels"] = layout == "panels"
    ctx["light"] = mode == "light"
    ctx["mode_switch"] = ctx["panels"] and bool(switch)
    if ctx.get("fullbleed"):
        ctx["fullbleed"] = fullbleed_context(ctx["fullbleed"], depth)
        if ctx["fullbleed"].get("flat"):
            flat = ctx["fullbleed"]["flat"]
            shot_context(flat, ctx["light"])
            # which part of the shot to keep where the panel crops it (a phone, a short screen)
            focus = flat.get("focus") or ""
            if focus and not re.fullmatch(r"\d{1,3}% \d{1,3}%", focus):
                raise ValueError('fullbleed.image.focus: give two percentages, across then down, e.g. "88% 50%"')
            flat["focus_style"] = f' style="object-position: {focus}"' if focus else ""
    hero = ctx["hero"]
    ctx.setdefault("nav", {})
    ctx["cta"] = dict(ctx.get("cta") or {})
    ctx["cta"].setdefault("title", hero["headline"])
    ctx["cta"]["primary"] = hero["primary"]
    ctx["cta"]["secondary"] = hero.get("secondary")
    ctx["footer"] = dict(ctx.get("footer") or {})
    ctx["footer"].setdefault("maker", ctx["name"])
    if ctx["footer"].get("maker") and ctx["footer"]["maker"] in (ctx["footer"].get("copyright") or ""):
        ctx["footer"]["maker"] = ""  # the copyright names them already
    for _, img in shots(ctx):
        shot_context(img, ctx["light"])
    # with no device the panels hero is wide: the pitch as a row above a full-width stage
    ctx["hero_wide"] = ctx["panels"] and not hero.get("device")
    ctx["hero_icon"] = hero.get("icon") or ctx["cta"].get("icon")
    if ctx["hero_wide"] and (ctx["nav"].get("logo") or {}).get("src"):
        ctx["hero_icon"] = None  # the nav shows the logo already
    intro = ctx.get("intro")
    if isinstance(intro, dict) and intro.get("relay"):
        # two loops that take turns, with a bridge naming each step between them
        media = list(intro.get("media") or [])
        intro["relay_first"], intro["relay_rest"] = media[:1], media[1:]
        intro["relay_steps"] = [{"n": i + 1, "step": m.get("step", "")} for i, m in enumerate(media)]
    # A backdrop's light version gets its own key: "light" alone would also match the
    # page-wide light flag when the backdrop has none.
    backdrop = hero.get("backdrop")
    if isinstance(backdrop, dict):
        hero["backdrop"] = dict(backdrop, light_src=backdrop.get("light") or "")
    image = hero.get("image") or {}
    ctx["og_image"] = image.get("src")
    ctx["page_title"] = f"{ctx['name']}: {ctx['tagline']}" if ctx.get("tagline") else ctx["name"]
    ctx["page_description"] = ctx.get("tagline") or hero.get("lead") or ""
    return ctx


def write_extras(out_dir, template_dir, names, wanted):
    """Copy optional files beside the page, or remove them so a rebuild leaves none stale."""
    for name in names:
        target = os.path.join(out_dir, name)
        if wanted:
            with open(target, "w", encoding="utf-8") as f:
                f.write(read(os.path.join(template_dir, name)))
        elif os.path.exists(target):
            os.remove(target)


def build(copy, out_dir, template_dir=TEMPLATE_DIR, depth=False, layout="stack", mode="dark", switch=True,
          mobile=True):
    """Write index.html and styles.css (depth.css and depth.js with depth=True, panels.css
    with layout="panels"); return the sections rendered, in order. A panels page carries a
    dark/light switch in its nav unless switch=False. mobile=False leaves hero.device out:
    no phone pane, so a panels hero has two panes."""
    if layout not in LAYOUTS:
        raise ValueError(f"layout {layout!r}: use one of {', '.join(LAYOUTS)}")
    if mode not in MODES:
        raise ValueError(f"mode {mode!r}: use one of {', '.join(MODES)}")
    if mode == "light" and layout != "panels":
        raise ValueError("--mode light needs --layout panels; the stacked page is dark")
    if depth and layout == "panels":
        raise ValueError("--layout panels gets its depth from images and video; build it without --depth")
    require(copy)
    extra_css = theme_css(copy.get("theme"))
    ctx = context(copy, depth, layout, mode, switch, mobile)
    sections, parts = [], []
    for name in SECTION_ORDER:
        if name not in ALWAYS and not copy.get(name):
            continue
        partial = read(os.path.join(template_dir, "sections", f"{name}.html"))
        parts.append(render_template(partial, ctx).strip())
        sections.append(name)
    ctx["sections"] = "\n\n".join(parts)
    page = render_template(read(os.path.join(template_dir, "index.html")), ctx)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    css = read(os.path.join(template_dir, "tokens.css")) + "\n" + read(os.path.join(template_dir, "page.css"))
    if extra_css:
        css += "\n/* theme from copy.json */\n" + extra_css
    with open(os.path.join(out_dir, "styles.css"), "w", encoding="utf-8") as f:
        f.write(css)
    write_extras(out_dir, template_dir, DEPTH_FILES, depth)
    write_extras(out_dir, template_dir, PANELS_FILES, layout == "panels")
    return sections


# -------------------------------------------------------------------- lint --
def walk(node, path=""):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from walk(v, f"{path}.{k}" if path else k)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk(v, f"{path}[{i}]")
    else:
        yield path, node


def images(node, path=""):
    if isinstance(node, dict):
        if "src" in node:
            yield path, node
        for k, v in node.items():
            if isinstance(v, (dict, list)):
                yield from images(v, f"{path}.{k}" if path else k)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from images(v, f"{path}[{i}]")


def words(text):
    return len(re.findall(r"\S+", text))


def command_lines(node, path=""):
    """(where, line) for every line of every string in the copy."""
    if isinstance(node, dict):
        for k, v in node.items():
            yield from command_lines(v, f"{path}.{k}" if path else k)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from command_lines(v, f"{path}[{i}]")
    elif isinstance(node, str):
        for line in node.splitlines():
            yield path, line


def lint(copy, out_dir, repo=None, mobile=True, command=None):
    problems = []
    if command and command.get("use"):
        others = [n for n in command.get("names") or [] if n != command["use"]]
        for where, line in command_lines(copy):
            typed = line.strip().removeprefix("$ ").split()
            if typed and typed[0] in others:
                problems.append(f"{where}: '{line.strip()}' types {typed[0]}; the page shows the command "
                                f"as {command['use']}")
    if not mobile and (copy.get("hero") or {}).get("device"):
        copy = copymod.deepcopy(copy)
        copy["hero"].pop("device")
    hero = copy.get("hero") or {}
    headline = " ".join(filter(None, [hero.get("headline"), hero.get("headline_dim")]))
    n = words(headline)
    if n > MAX_HEADLINE_WORDS:
        both = " with headline_dim" if hero.get("headline_dim") else ""
        problems.append(f"hero.headline: {n} words{both} (keep it to {MAX_HEADLINE_WORDS} or fewer)")
    for path, value in walk(copy):
        if not isinstance(value, str):
            continue
        leaf = path.rsplit(".", 1)[-1]
        if leaf in TEXT_KEYS and words(value) > MAX_BLOCK_WORDS:
            problems.append(f"{path}: {words(value)} words (aim for about 40, at most {MAX_BLOCK_WORDS})")
        low = value.lower()
        for word in BANNED:
            if re.search(rf"(?<![\w-]){re.escape(word)}(?![\w-])", low):
                problems.append(f"{path}: avoid \"{word}\"; say what it does instead")
    for section, key in CLAIM_LISTS:
        for i, item in enumerate((copy.get(section) or {}).get(key) or []):
            where = f"{section}.{key}[{i}]"
            source = item.get("source") if isinstance(item, dict) else None
            if not source:
                problems.append(f"{where}: no source; name the repo file that backs this claim")
            elif repo and not os.path.exists(os.path.join(repo, re.split(r"[:#]", source, maxsplit=1)[0])):
                problems.append(f"{where}: source {source} not found in the repo")
    intro = copy.get("intro") or {}
    if intro.get("relay"):
        media = intro.get("media") or []
        if len(media) != 2 or not all(m.get("video") for m in media):
            problems.append("intro.relay: needs exactly two media tiles, each with a video")
        for i, m in enumerate(media):
            if not m.get("step"):
                problems.append(f"intro.media[{i}]: a relay tile needs a step label (\"step\")")
    seen = {}
    for path, img in shots(copy):
        if img.get("light") and img.get("video") and not img.get("light_video"):
            problems.append(f"{path}: a light version of a video needs light_video too (or drop video)")
        for key in ("src", "video"):
            if img.get(key):
                if img[key] in seen and seen[img[key]] != path:
                    problems.append(f"{path}.{key}: {img[key]} is shown twice (also {seen[img[key]]}); "
                                    "show each shot once")
                seen.setdefault(img[key], path)
    for path, img in images(copy):
        for key in ("src", "poster", "video", "light", "light_video"):
            src = img.get(key)
            if not src:
                continue
            if re.match(r"^[a-z]+://", src) or src.startswith("//"):
                problems.append(f"{path}.{key}: {src} is remote; keep images in the page folder")
            elif not os.path.exists(os.path.join(out_dir, src)):
                problems.append(f"{path}.{key}: {src} not found in {out_dir}")
        if "alt" not in img:
            problems.append(f"{path}: no alt text (use \"\" only for decoration)")
    return problems


def truth(value):
    low = value.strip().lower()
    if low in ("true", "yes", "1", "on"):
        return True
    if low in ("false", "no", "0", "off"):
        return False
    raise argparse.ArgumentTypeError(f"{value!r}: use true or false")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("copy", help="copy.json")
    p.add_argument("--out", required=True, help="output folder (index.html, styles.css)")
    p.add_argument("--repo", help="repository the claims' sources are checked against")
    p.add_argument("--strict", action="store_true", help="exit 1 when the lint finds problems")
    p.add_argument("--depth", action="store_true",
                   help="add the 3D layer: layered hero, fanned deck, angled callout, tilting cards")
    p.add_argument("--answers", help="landing/answers.json from interview.py: its answers choose "
                   "--layout, --mode, the switch and --mobile; a flag given here wins")
    p.add_argument("--record", help="add this step to a build script, e.g. landing/build.sh "
                   "(or set REXIFY_RECORD)")
    p.add_argument("--layout", choices=LAYOUTS, default=None,
                   help="stack (stacked sections) or panels (a page of rounded panels)")
    p.add_argument("--mode", choices=MODES, default=None,
                   help="dark (default) or light; light needs --layout panels")
    p.add_argument("--no-switch", dest="switch", action="store_false", default=None,
                   help="leave out the dark/light switch a panels page puts in its nav")
    p.add_argument("--mobile", type=truth, default=None, metavar="true|false",
                   help="false leaves out the device demo (hero.device), for a project with no phone story")
    argv = list(sys.argv[1:] if argv is None else argv)
    args = p.parse_args(argv)
    chosen = {"layout": "stack", "mode": "dark", "switch": True, "mobile": True}
    if args.answers:
        from_answers, still_open = interview.build_options(args.answers)
        chosen.update(from_answers)
        if still_open:
            print(f"answers: not answered yet: {', '.join(still_open)} (using the suggestion; "
                  f"ask with interview.py ask {args.answers})")
    for key in chosen:
        if getattr(args, key) is None:
            setattr(args, key, chosen[key])
    with open(args.copy, encoding="utf-8") as f:
        copy = json.load(f)
    try:
        sections = build(copy, args.out, depth=args.depth, layout=args.layout, mode=args.mode,
                         switch=args.switch, mobile=args.mobile)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    layer = " (with the 3D layer: depth.css, depth.js)" if args.depth else ""
    if args.layout == "panels":
        layer = f" (in {args.mode} panels: panels.css)"
    print(f"wrote {os.path.join(args.out, 'index.html')}: {', '.join(sections)}{layer}")
    rec = record.target(args.record)
    if rec:
        record.record(rec, "python3", "build_page.py", record.strip(argv)[0],
                      [os.path.join(args.out, "index.html")])
    command = interview.command_choice(args.answers) if args.answers else None
    problems = lint(copy, args.out, args.repo, mobile=args.mobile, command=command)
    for problem in problems:
        print(f"lint: {problem}")
    if not problems:
        print("lint: clean")
    return 1 if (problems and args.strict) else 0


if __name__ == "__main__":
    sys.exit(main())
