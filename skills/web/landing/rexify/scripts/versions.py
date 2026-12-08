#!/usr/bin/env python3
"""A page is made in rounds. Keep each round, never overwrite one, say what changed and why,
and compare two rounds side by side.

    python3 scripts/versions.py snapshot landing --note "dark by default; phone pane removed"
    python3 scripts/versions.py list landing
    python3 scripts/versions.py compare landing v1 v2 [--shot screen-1440x900.png] [--out FILE]
    python3 scripts/versions.py sheet img/a.png img/b.png img/c.png --labels A,B,C --out landing/review/sheet.png

snapshot copies the page (index.html, its CSS, images, videos, copy, answers, build.sh and the
review) into landing/versions/vN/ with NOTE.md; "current" names the page as it is now.
compare puts the same review screenshot of two rounds side by side (run review.js first).
sheet lays pictures out in a labelled grid, to show choices at a checkpoint.
compare and sheet need Pillow.
"""
import argparse
import datetime
import os
import re
import shutil
import sys

KEEP_OUT = {"versions", "node_modules", ".git", "__pycache__"}


def rounds(land):
    base = os.path.join(land, "versions")
    if not os.path.isdir(base):
        return []
    found = [d for d in os.listdir(base) if re.fullmatch(r"v\d+", d) and os.path.isdir(os.path.join(base, d))]
    return sorted(found, key=lambda d: int(d[1:]))


def snapshot(land, note):
    if not note or not note.strip():
        raise SystemExit("versions: say what changed and why (--note)")
    have = rounds(land)
    name = f"v{int(have[-1][1:]) + 1 if have else 1}"
    dest = os.path.join(land, "versions", name)
    shutil.copytree(land, dest, ignore=lambda d, names: [n for n in names if n in KEEP_OUT])
    when = datetime.date.today().isoformat()
    with open(os.path.join(dest, "NOTE.md"), "w", encoding="utf-8") as f:
        f.write(f"# {name}\n\n{when}\n\n{note.strip()}\n")
    return name


def listing(land):
    out = []
    for name in rounds(land):
        path = os.path.join(land, "versions", name, "NOTE.md")
        note = ""
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                lines = [l for l in f.read().splitlines() if l.strip() and not l.startswith("#")]
            note = lines[-1] if lines else ""
        out.append((name, note))
    return out


def folder(land, name):
    return land if name == "current" else os.path.join(land, "versions", name)


def _font(size):
    from PIL import ImageFont
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/System/Library/Fonts/Helvetica.ttc",
                 "C:/Windows/Fonts/arial.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def labelled_row(images, labels, out, height=None):
    from PIL import Image, ImageDraw
    height = height or max(im.height for im in images)
    scaled = [im.convert("RGB").resize((max(1, round(im.width * height / im.height)), height)) for im in images]
    pad, head = 16, 40
    W = sum(im.width for im in scaled) + pad * (len(scaled) + 1)
    sheet = Image.new("RGB", (W, height + head + pad), (24, 24, 27))
    draw, font, x = ImageDraw.Draw(sheet), _font(22), pad
    for im, label in zip(scaled, labels):
        draw.text((x, 9), label, fill=(235, 235, 240), font=font)
        sheet.paste(im, (x, head))
        x += im.width + pad
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    sheet.save(out)
    return out


def compare(land, a, b, shot, out):
    from PIL import Image
    pics = []
    for name in (a, b):
        path = os.path.join(folder(land, name), "review", shot)
        if not os.path.exists(path):
            raise SystemExit(f"versions: {name} has no review/{shot}; run review.js on it first")
        pics.append(Image.open(path))
    labels = [f"{n}: {dict(listing(land)).get(n, '')}".rstrip(": ") if n != "current" else "current" for n in (a, b)]
    return labelled_row(pics, labels, out, height=min(900, max(p.height for p in pics)))


def sheet(paths, out, labels=None, per_row=3):
    from PIL import Image
    labels = labels or [os.path.basename(p) for p in paths]
    if len(labels) != len(paths):
        raise SystemExit("versions: give one label per picture")
    rows = []
    for i in range(0, len(paths), per_row):
        part = [Image.open(p) for p in paths[i:i + per_row]]
        tmp = out + f".row{i}.png"
        labelled_row(part, labels[i:i + per_row], tmp, height=min(480, max(p.height for p in part)))
        rows.append(tmp)
    ims = [Image.open(r) for r in rows]
    full = Image.new("RGB", (max(i.width for i in ims), sum(i.height for i in ims)), (24, 24, 27))
    y = 0
    for im in ims:
        full.paste(im, (0, y))
        y += im.height
    full.save(out)
    for r in rows:
        os.remove(r)
    return labels


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("snapshot")
    s.add_argument("landing")
    s.add_argument("--note", required=True, help="what changed and why")
    sub.add_parser("list").add_argument("landing")
    c = sub.add_parser("compare")
    c.add_argument("landing")
    c.add_argument("a")
    c.add_argument("b")
    c.add_argument("--shot", default="screen-1440x900.png", help="a review screenshot's file name")
    c.add_argument("--out")
    h = sub.add_parser("sheet")
    h.add_argument("pictures", nargs="+")
    h.add_argument("--labels", help="comma-separated, one per picture (default: file names)")
    h.add_argument("--out", required=True)
    args = p.parse_args(argv)
    if args.cmd == "snapshot":
        print(f"kept {snapshot(args.landing, args.note)} in {os.path.join(args.landing, 'versions')}")
    elif args.cmd == "list":
        for name, note in listing(args.landing):
            print(f"{name}: {note}")
    elif args.cmd == "compare":
        out = args.out or os.path.join(args.landing, "versions", f"{args.a}-{args.b}.png")
        print(f"wrote {compare(args.landing, args.a, args.b, args.shot, out)}")
    elif args.cmd == "sheet":
        labels = args.labels.split(",") if args.labels else None
        sheet(args.pictures, args.out, labels)
        print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
