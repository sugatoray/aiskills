"""Tests for versions.py: a page is made in rounds, so each round is kept (never overwritten),
with a note on what changed and why, and two rounds can be compared side by side; and a
contact sheet of pictures for a checkpoint.

Run with the rest, from the repository root:
    python3 -m unittest discover -s skills/web/landing/rexify/tests -p 'test_*.py'
"""
import os
import tempfile
import unittest

from test_scripts import SKILL, load, run, solid_png, write_tree  # noqa: E402

try:
    from PIL import Image
    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False

VERSIONS = os.path.join(SKILL, "scripts", "versions.py")


class VersionsTest(unittest.TestCase):
    def setUp(self):
        self.v = load("versions")
        self.dir = tempfile.TemporaryDirectory()
        self.land = os.path.join(self.dir.name, "landing")
        write_tree(self.land, {"index.html": "<p>one</p>", "copy.json": "{}", "img/a.png": b"x",
                               "review/review.json": "{}"})

    def tearDown(self):
        self.dir.cleanup()

    def test_a_snapshot_keeps_the_page_and_its_note(self):
        name = self.v.snapshot(self.land, "first round: dark, panels")
        self.assertEqual(name, "v1")
        kept = os.path.join(self.land, "versions", "v1")
        for f in ("index.html", "copy.json", "img/a.png", "review/review.json", "NOTE.md"):
            self.assertTrue(os.path.exists(os.path.join(kept, f)), f)
        with open(os.path.join(kept, "NOTE.md")) as f:
            self.assertIn("first round: dark, panels", f.read())

    def test_snapshots_never_overwrite_and_never_nest(self):
        self.v.snapshot(self.land, "one")
        with open(os.path.join(self.land, "index.html"), "w") as f:
            f.write("<p>two</p>")
        self.assertEqual(self.v.snapshot(self.land, "two"), "v2")
        with open(os.path.join(self.land, "versions", "v1", "index.html")) as f:
            self.assertEqual(f.read(), "<p>one</p>")
        self.assertFalse(os.path.exists(os.path.join(self.land, "versions", "v2", "versions")))

    def test_a_note_is_required(self):
        with self.assertRaises(SystemExit):
            self.v.snapshot(self.land, "  ")

    def test_list(self):
        self.v.snapshot(self.land, "one")
        self.v.snapshot(self.land, "two")
        self.assertEqual([(n, note) for n, note in self.v.listing(self.land)], [("v1", "one"), ("v2", "two")])

    @unittest.skipUnless(HAS_PILLOW, "needs Pillow")
    def test_compare_puts_two_rounds_side_by_side(self):
        solid_png(os.path.join(self.land, "review", "screen-1440x900.png"), 144, 90, (200, 0, 0))
        self.v.snapshot(self.land, "red")
        solid_png(os.path.join(self.land, "review", "screen-1440x900.png"), 144, 90, (0, 0, 200))
        out = os.path.join(self.land, "versions", "v1-current.png")
        self.v.compare(self.land, "v1", "current", "screen-1440x900.png", out)
        im = Image.open(out).convert("RGB")
        self.assertGreater(im.width, 2 * 144 - 1)
        left = im.getpixel((30, im.height - 40))
        right = im.getpixel((im.width - 30, im.height - 40))
        self.assertGreater(left[0], left[2])
        self.assertGreater(right[2], right[0])

    def test_compare_says_what_is_missing(self):
        self.v.snapshot(self.land, "one")
        with self.assertRaises(SystemExit) as e:
            self.v.compare(self.land, "v1", "current", "screen-1440x900.png", os.path.join(self.dir.name, "x.png"))
        self.assertIn("review.js", str(e.exception))

    @unittest.skipUnless(HAS_PILLOW, "needs Pillow")
    def test_a_contact_sheet_labels_every_picture(self):
        for i, c in enumerate([(255, 0, 0), (0, 255, 0), (0, 0, 255)]):
            solid_png(os.path.join(self.land, "img", f"opt{i}.png"), 160, 90, c)
        out = os.path.join(self.land, "review", "sheet.png")
        names = self.v.sheet([os.path.join(self.land, "img", f"opt{i}.png") for i in range(3)], out,
                             labels=["A", "B", "C"])
        self.assertEqual(names, ["A", "B", "C"])
        im = Image.open(out)
        self.assertGreater(im.width, 160)

    def test_command_line(self):
        r = run("python3", VERSIONS, "snapshot", self.land, "--note", "first")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("v1", r.stdout)
        r = run("python3", VERSIONS, "list", self.land)
        self.assertIn("v1: first", r.stdout)


class VersionsDocsTest(unittest.TestCase):
    def test_documented(self):
        with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("versions.py snapshot", text)
        self.assertIn("versions.py compare", text)
        self.assertIn("versions.py sheet", text)


if __name__ == "__main__":
    unittest.main()
