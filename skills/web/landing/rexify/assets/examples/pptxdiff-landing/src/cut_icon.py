#!/usr/bin/env python3
"""Cut pptxdiff's icon out along the outside of its orange border.

The icon (src/icon.png, from pptxdiff's docs/assets/) is a rounded square with an orange
border on a white square: its white corners show as a white box on the page's dark panels.
This keeps everything from the border inwards and makes the white outside it transparent.
At the border's soft outer edge, a pixel's distance from white becomes its opacity and its
colour becomes the border's own, so the edge stays smooth with no white halo.

    python3 cut_icon.py IN.png OUT.png

Needs Pillow.
"""
import sys

from PIL import Image, ImageDraw

WHITE = (255, 255, 255)
FLOOR = 0.08   # below this far from white (as a share of the border's distance), fully clear


def data(im):
    """An image's pixels in order (get_flattened_data on newer Pillow, getdata before it)."""
    return list(im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata())


def distance(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


def border_colour(im):
    """The border's orange: the most saturated pixel across the left edge at mid height."""
    w, h = im.size
    row = [im.getpixel((x, h // 2)) for x in range(w // 6)]
    return max(row, key=lambda p: p[0] - (p[1] + p[2]) / 2)


def cut(src, out):
    im = Image.open(src).convert("RGB")
    w, h = im.size
    orange = border_colour(im)
    full = distance(orange, WHITE)
    share = [min(1.0, distance(p, WHITE) / full) for p in data(im)]
    # the white outside: everything near white that the corners reach
    near_white = Image.new("L", (w, h))
    near_white.putdata([255 if s < 0.5 else 0 for s in share])
    for corner in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        if near_white.getpixel(corner) == 255:
            ImageDraw.floodfill(near_white, corner, 128, thresh=0)
    outside = data(near_white)
    pixels = []
    for p, s, o in zip(data(im), share, outside):
        if o != 128:
            pixels.append(p + (255,))
        elif s < FLOOR:
            pixels.append((0, 0, 0, 0))
        else:
            pixels.append(orange + (round(255 * s),))
    cutout = Image.new("RGBA", (w, h))
    cutout.putdata(pixels)
    cutout.save(out)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: cut_icon.py IN.png OUT.png")
    cut(sys.argv[1], sys.argv[2])
