"""Tests for single_file.py, which folds a built landing page and everything it loads into one
HTML file. The example page made with it has its own tests in
assets/examples/aiskills-landing/tests/.

Run with the rest, from the repository root:
    python3 -m unittest discover -s skills/web/landing/rexify/tests -p 'test_*.py'
"""
import base64
import os
import re
import tempfile
import unittest

from test_scripts import (  # noqa: E402
    SKILL,
    has_playwright,
    load,
    run,
    write_tree,
    TINY_PNG,
)

HAS_PLAYWRIGHT = has_playwright()
try:
    from PIL import Image
    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False


def real_png(path):
    """A PNG Pillow can read (TINY_PNG is enough for a browser, not for Pillow)."""
    Image.new("RGB", (8, 8), (40, 80, 160)).save(path)
# an attribute that points at a file next to the page, not inlined
LOCAL_REF = re.compile(r'''\b(?:src|poster|data-src|data-poster|href)="(?!data:|https?:|mailto:|#)[^"]+"''')


class SingleFileTest(unittest.TestCase):
    def setUp(self):
        self.s = load("single_file")
        self.dir = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.dir.name, "landing")
        write_tree(self.root, {
            "index.html": (
                '<!doctype html><html><head><link rel="stylesheet" href="styles.css">'
                '<link rel="stylesheet" href="panels.css"></head><body>'
                '<a href="#top">top</a><a href="https://example.com/docs">Docs</a>'
                '<img src="img/a.png" alt="">'
                '<video src="video/a.mp4" poster="img/a.png"></video>'
                '<video class="shot--light" data-src="video/b.mp4" data-poster="img/a.png"></video>'
                '</body></html>'),
            "styles.css": "body{background:url(img/bg.png)}",
            "panels.css": ".x{color:red}",
            "img/a.png": TINY_PNG,
            "img/bg.png": TINY_PNG,
            "video/a.mp4": b"\x00\x00\x00\x18ftypmp42",
            "video/b.mp4": b"\x00\x00\x00\x18ftypisom",
        })
        self.out = os.path.join(self.dir.name, "one.html")

    def tearDown(self):
        self.dir.cleanup()

    def bundle(self, **kw):
        self.s.bundle(os.path.join(self.root, "index.html"), self.out, **kw)
        with open(self.out, encoding="utf-8") as f:
            return f.read()

    def test_stylesheets_are_inlined(self):
        page = self.bundle()
        self.assertNotIn('rel="stylesheet"', page)
        self.assertIn(".x{color:red}", page)
        self.assertRegex(page, r"url\(data:image/png;base64,")

    def test_every_local_file_becomes_a_data_uri(self):
        page = self.bundle()
        self.assertEqual(LOCAL_REF.findall(page), [])
        b64 = base64.b64encode(TINY_PNG).decode()
        self.assertIn(f'src="data:image/png;base64,{b64}"', page)
        self.assertIn('src="data:video/mp4;base64,', page)

    def test_deferred_videos_stay_deferred(self):
        page = self.bundle()
        self.assertRegex(page, r'<video class="shot--light" data-src="data:video/mp4;base64,[^"]+" '
                               r'data-poster="data:image/png;base64,')

    def test_links_and_anchors_are_left_alone(self):
        page = self.bundle()
        self.assertIn('href="#top"', page)
        self.assertIn('href="https://example.com/docs"', page)

    @unittest.skipUnless(HAS_PILLOW, "needs Pillow")
    def test_webp_shrinks_pngs(self):
        for name in ("a.png", "bg.png"):
            real_png(os.path.join(self.root, "img", name))
        page = self.bundle(webp=80)
        self.assertNotIn("data:image/png", page)
        self.assertIn("data:image/webp;base64,", page)

    def test_a_missing_file_stops_it(self):
        os.remove(os.path.join(self.root, "video", "b.mp4"))
        with self.assertRaises(SystemExit) as e:
            self.bundle()
        self.assertIn("video/b.mp4", str(e.exception))

    def test_an_unreadable_png_stays_a_png(self):
        page = self.bundle(webp=80) if HAS_PILLOW else self.bundle()
        self.assertIn("data:image/png;base64,", page)

    def test_command_line(self):
        r = run("python3", os.path.join(SKILL, "scripts", "single_file.py"),
                os.path.join(self.root, "index.html"), "--out", self.out)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.exists(self.out))


class ExamplesFolderTest(unittest.TestCase):
    """Examples live in assets/examples/, as in the other skills; there is no assets/example/."""

    def test_one_examples_folder(self):
        assets = os.path.join(SKILL, "assets")
        self.assertFalse(os.path.exists(os.path.join(assets, "example")))
        self.assertTrue(os.path.isfile(os.path.join(assets, "examples", "aiskills-landing", "aiskills-landing.html")))
        self.assertTrue(os.path.isfile(os.path.join(assets, "examples", "copy.example.json")))

    def test_no_doc_names_the_old_folder(self):
        for name in ("SKILL.md", "README.md", "CHANGELOG.md", ".skillsignore"):
            with open(os.path.join(SKILL, name), encoding="utf-8") as f:
                self.assertNotIn("assets/example/", f.read(), name)


class SingleFileDocsTest(unittest.TestCase):
    def test_documented(self):
        with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as f:
            self.assertIn("single_file.py", f.read())


if __name__ == "__main__":
    unittest.main()
