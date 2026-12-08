#!/usr/bin/env python3
"""Fold a built landing page into one HTML file: its stylesheets inlined, and every image and
video it loads (src, poster, data-src, data-poster, and url() in the CSS) as a data: URI.
Links to other pages and #anchors are left alone. Deferred videos stay deferred.

    python3 scripts/single_file.py landing/index.html --out landing-one.html [--webp 80]

--webp QUALITY re-encodes PNGs as WebP (needs Pillow) to keep the file small. A file the
page names but that is missing stops it.
"""
import argparse
import base64
import io
import mimetypes
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import record  # noqa: E402

TYPES = {".png": "image/png", ".webp": "image/webp", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
         ".gif": "image/gif", ".svg": "image/svg+xml", ".mp4": "video/mp4", ".webm": "video/webm",
         ".woff2": "font/woff2", ".woff": "font/woff"}
LINK = re.compile(r'<link rel="stylesheet" href="([^"]+)">')
ATTR = re.compile(r'\b(src|poster|data-src|data-poster)="([^"]+)"')
URL = re.compile(r'url\((["\']?)([^)"\']+)\1\)')


def external(ref):
    return ref.startswith(("data:", "http:", "https:", "mailto:", "#", "//"))


def data_uri(path, webp=None):
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    ext = os.path.splitext(path)[1].lower()
    kind = TYPES.get(ext) or mimetypes.guess_type(path)[0] or "application/octet-stream"
    with open(path, "rb") as f:
        raw = f.read()
    if webp and ext == ".png":
        try:
            from PIL import Image
        except ImportError:
            raise SystemExit("single_file: --webp needs Pillow (pip install pillow)")
        try:
            buf = io.BytesIO()
            Image.open(io.BytesIO(raw)).save(buf, "WEBP", quality=int(webp), method=6)
            raw, kind = buf.getvalue(), "image/webp"
        except Exception as e:  # an unreadable PNG stays a PNG
            print(f"single_file: kept {os.path.basename(path)} as PNG ({e})", file=sys.stderr)
    return f"data:{kind};base64,{base64.b64encode(raw).decode()}"


def bundle(index, out, webp=None):
    root = os.path.dirname(os.path.abspath(index))
    cache = {}

    def inline(ref, base):
        if external(ref):
            return ref
        path = os.path.normpath(os.path.join(base, ref))
        if path not in cache:
            try:
                cache[path] = data_uri(path, webp)
            except FileNotFoundError:
                raise SystemExit(f"single_file: {os.path.relpath(path, root)} is named by the page "
                                 "but missing")
        return cache[path]

    def css(href):
        path = os.path.join(root, href)
        if not os.path.isfile(path):
            raise SystemExit(f"single_file: {href} is named by the page but missing")
        with open(path, encoding="utf-8") as f:
            text = f.read()
        base = os.path.dirname(path)
        text = URL.sub(lambda m: f"url({inline(m.group(2), base)})", text)
        return f"<style>\n{text}\n</style>"

    with open(index, encoding="utf-8") as f:
        page = f.read()
    page = LINK.sub(lambda m: m.group(0) if external(m.group(1)) else css(m.group(1)), page)
    page = ATTR.sub(lambda m: f'{m.group(1)}="{inline(m.group(2), root)}"', page)
    # inline style="...url(...)" too
    page = URL.sub(lambda m: f"url({inline(m.group(2), root)})", page)
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("index", help="the built page, e.g. landing/index.html")
    ap.add_argument("--out", required=True, help="the single HTML file to write")
    ap.add_argument("--webp", type=int, metavar="QUALITY", help="re-encode PNGs as WebP (1-100)")
    ap.add_argument("--record", help="add this step to a build script (or set REXIFY_RECORD)")
    argv = list(sys.argv[1:] if argv is None else argv)
    a = ap.parse_args(argv)
    bundle(a.index, a.out, a.webp)
    rec = record.target(a.record)
    if rec:
        record.record(rec, "python3", "single_file.py", record.strip(argv)[0], [a.out])
    print(f"wrote {a.out} ({os.path.getsize(a.out) / 1024 / 1024:.1f} MB)")


if __name__ == "__main__":
    main(sys.argv[1:])
