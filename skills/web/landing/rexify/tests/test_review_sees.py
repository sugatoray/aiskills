"""Tests for review.js reviewing what a person sees: real screen shapes (does the hero fit the
first screen?), both modes of a page with a switch, motion (posters, first frames, loop seams)
and the page's weight (what the first load fetches, and nothing hidden).

Run with the rest, from the repository root:
    python3 -m unittest discover -s skills/web/landing/rexify/tests -p 'test_*.py'
"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from test_scripts import (  # noqa: E402
    REVIEW, SKILL, example_copy, example_images, has_playwright, load, run, solid_png, write_tree, TINY_PNG)

HAS_FFMPEG = bool(shutil.which("ffmpeg"))
SWITCH = """<button data-mode-switch aria-label="Light mode"></button>
<script>document.addEventListener("click", e => { if (e.target.closest("[data-mode-switch]"))
  document.body.classList.toggle("panels--light"); });</script>"""


def page(body, cls="", head=""):
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>html,body{{margin:0}}{head}</style></head>'
            f'<body class="{cls}">{body}</body></html>')


def video(path, color, seconds=1, change_to=None):
    """A small H.264 clip of one colour, or one that turns to another half way."""
    src = f"color=c={color}:s=160x90:d={seconds}:r=10"
    vf = []
    if change_to:
        vf = ["-vf", f"drawbox=enable='gte(t,{seconds / 2})':c={change_to}:t=fill"]
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", src, *vf, "-pix_fmt", "yuv420p", path],
                   check=True)


def noisy_video(path):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=160x90:d=1:r=10",
                    "-pix_fmt", "yuv420p", path], check=True)


def frame(video_path, png):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", video_path, "-frames:v", "1", png], check=True)


@unittest.skipUnless(has_playwright(), "needs Node, Playwright and Chromium")
class ReviewSeesTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.dir.name, "landing")
        os.makedirs(os.path.join(self.root, "img"))
        os.makedirs(os.path.join(self.root, "video"))

    def tearDown(self):
        self.dir.cleanup()

    def review(self, html, *extra):
        with open(os.path.join(self.root, "index.html"), "w") as f:
            f.write(html)
        r = run("node", REVIEW, os.path.join(self.root, "index.html"), "--widths", "1280", *extra)
        with open(os.path.join(self.root, "review", "review.json")) as f:
            return r, json.load(f)

    # -- screen shapes
    def tall_hero(self, cls):
        solid_png(os.path.join(self.root, "img", "shot.png"), 400, 1600, (40, 60, 90))
        return page('<section data-section="hero"><img data-shot data-width="400" data-text="40" '
                    'src="img/shot.png" alt="the product" style="display:block;width:400px"></section>', cls)

    def test_a_hero_that_starts_on_the_first_screen_and_fits_the_window_passes(self):
        solid_png(os.path.join(self.root, "img", "shot.png"), 400, 600, (40, 60, 90))
        html = page('<div style="height:500px"></div><section data-section="hero"><img data-shot '
                    'data-width="400" data-text="40" src="img/shot.png" alt="x" style="display:block"></section>',
                    "panels")
        r, rep = self.review(html, "--screens", "1440x900")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("scroll of 200px", " ".join(rep["screens"][0]["notes"]))

    def test_a_panels_hero_cut_by_the_first_screen_fails(self):
        r, rep = self.review(self.tall_hero("panels"), "--screens", "1440x900")
        self.assertEqual(r.returncode, 1, r.stdout)
        s = rep["screens"][0]
        self.assertEqual((s["width"], s["height"]), (1440, 900))
        self.assertFalse(s["ok"])
        self.assertIn("cut", s["hero"])
        self.assertTrue(os.path.exists(os.path.join(self.root, "review", s["screenshot"])))
        self.assertIn("1440x900", r.stdout)

    def test_a_pinned_nav_takes_its_height_from_the_window(self):
        # 860px fits a 900px window, but not the 820px a pinned 80px nav leaves
        solid_png(os.path.join(self.root, "img", "shot.png"), 400, 860, (40, 60, 90))
        html = page('<nav style="position:sticky;top:0;height:80px;background:#000"></nav>'
                    '<section data-section="hero"><img data-shot data-width="400" data-text="40" '
                    'src="img/shot.png" alt="x" style="display:block"></section>', "panels")
        r, rep = self.review(html, "--screens", "1440x900")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("820px", rep["screens"][0]["hero"])

    def test_a_stacked_hero_below_the_fold_is_only_noted(self):
        r, rep = self.review(self.tall_hero(""), "--screens", "1440x900")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertTrue(rep["screens"][0]["ok"])
        self.assertTrue(rep["screens"][0]["notes"])

    def test_the_default_screens_are_real_screen_shapes(self):
        solid_png(os.path.join(self.root, "img", "shot.png"), 40, 20, (40, 60, 90))
        r, rep = self.review(page('<section data-section="hero"><img data-shot src="img/shot.png" alt="x"></section>'))
        shapes = [(s["width"], s["height"]) for s in rep["screens"]]
        for shape in [(1280, 720), (1440, 900), (1920, 1080), (2560, 1440)]:
            self.assertIn(shape, shapes)
        self.assertTrue(any(w / h > 1.8 for w, h in shapes), "a short, wide window too")

    # -- both modes
    def test_a_page_with_a_switch_is_reviewed_in_both_modes(self):
        solid_png(os.path.join(self.root, "img", "ok.png"), 4, 4, (1, 2, 3))
        css = ".l{display:none} body.panels--light .l{display:block} body.panels--light .d{display:none}"
        html = page(SWITCH + '<img class="d" src="img/ok.png" alt="dark"><img class="l" src="img/missing.png" alt="light">',
                    "panels", css)
        r, rep = self.review(html, "--screens", "1280x720")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertTrue(rep["widths"][0]["ok"], "the built mode is fine")
        other = rep["switched"][0]
        self.assertEqual(other["mode"], "switched")
        self.assertFalse(other["ok"])
        self.assertIn("img/missing.png", other["brokenImages"])
        self.assertTrue(os.path.exists(os.path.join(self.root, "review", other["screenshot"])))

    def test_a_page_without_a_switch_is_reviewed_once(self):
        solid_png(os.path.join(self.root, "img", "ok.png"), 4, 4, (1, 2, 3))
        _, rep = self.review(page('<img src="img/ok.png" alt="x">'), "--screens", "1280x720")
        self.assertEqual(rep["switched"], [])

    # -- weight
    def test_hidden_pictures_must_not_load(self):
        solid_png(os.path.join(self.root, "img", "a.png"), 4, 4, (1, 2, 3))
        solid_png(os.path.join(self.root, "img", "b.png"), 4, 4, (3, 2, 1))
        r, rep = self.review(page('<img src="img/a.png" alt="a"><img style="display:none" src="img/b.png" alt="b">'),
                             "--screens", "1280x720")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertEqual(rep["weight"]["hiddenLoaded"], ["img/b.png"])
        self.assertIn("hidden", r.stdout)

    def test_a_lazy_hidden_picture_is_fine_and_weight_is_counted(self):
        solid_png(os.path.join(self.root, "img", "a.png"), 40, 40, (1, 2, 3))
        solid_png(os.path.join(self.root, "img", "b.png"), 4, 4, (3, 2, 1))
        r, rep = self.review(page('<img src="img/a.png" alt="a">'
                                  '<img loading="lazy" style="display:none" src="img/b.png" alt="b">'),
                             "--screens", "1280x720")
        self.assertEqual(r.returncode, 0, r.stdout)
        w = rep["weight"]
        self.assertEqual(w["hiddenLoaded"], [])
        self.assertGreater(w["firstLoadBytes"], os.path.getsize(os.path.join(self.root, "img", "a.png")))
        self.assertIn("img/a.png", w["files"])

    def test_a_page_over_budget_fails(self):
        solid_png(os.path.join(self.root, "img", "a.png"), 400, 400, (1, 2, 3))
        r, rep = self.review(page('<img src="img/a.png" alt="a">'), "--screens", "1280x720", "--budget", "0.0001")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertFalse(rep["weight"]["ok"])
        self.assertIn("MB", r.stdout)

    # -- motion
    @unittest.skipUnless(HAS_FFMPEG, "needs ffmpeg")
    def test_motion(self):
        v = lambda n: os.path.join(self.root, "video", n)  # noqa: E731
        noisy_video(v("good.mp4"))
        frame(v("good.mp4"), os.path.join(self.root, "img", "good.png"))
        video(v("blank.mp4"), "black")
        noisy_video(v("nopost.mp4"))
        noisy_video(v("jump.mp4"))
        solid_png(os.path.join(self.root, "img", "other.png"), 160, 90, (255, 255, 255))
        html = page('<video src="video/good.mp4" poster="img/good.png" muted loop></video>'
                    '<video src="video/blank.mp4" poster="img/good.png" muted></video>'
                    '<video src="video/nopost.mp4" muted></video>'
                    '<video src="video/jump.mp4" poster="img/other.png" muted></video>')
        r, rep = self.review(html, "--screens", "1280x720")
        m = {x["src"]: x for x in rep["motion"]}
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertTrue(m["video/good.mp4"]["ok"], m["video/good.mp4"])
        self.assertFalse(m["video/blank.mp4"]["ok"])
        self.assertIn("empty", " ".join(m["video/blank.mp4"]["problems"]))
        self.assertFalse(m["video/nopost.mp4"]["ok"])
        self.assertIn("poster", " ".join(m["video/nopost.mp4"]["problems"]))
        self.assertTrue(m["video/jump.mp4"]["ok"], "a jump is a note, not a failure")
        self.assertIn("jumps", " ".join(m["video/jump.mp4"]["notes"]))

    @unittest.skipUnless(HAS_FFMPEG, "needs ffmpeg")
    def test_a_loop_that_jumps_when_it_repeats_is_noted(self):
        v = os.path.join(self.root, "video", "seam.mp4")
        video(v, "black", seconds=2, change_to="white")
        noisy = os.path.join(self.root, "video", "n.mp4")
        noisy_video(noisy)
        frame(v, os.path.join(self.root, "img", "seam.png"))
        _, rep = self.review(page('<video src="video/seam.mp4" poster="img/seam.png" muted loop></video>'),
                             "--screens", "1280x720")
        notes = " ".join(rep["motion"][0]["notes"])
        self.assertIn("repeats", notes)

    # -- a real page still passes
    def test_a_built_panels_page_with_light_versions_passes(self):
        from test_light import light_copy
        b = load("build_page")
        copy = light_copy()
        light = [v for part in ("hero", "walkthrough", "callout", "fullbleed")
                 for img in [(copy.get(part) or {}).get("image") or (copy.get(part) or {}).get("media")]
                 if isinstance(img, dict) for v in (img.get("light"), img.get("light_video")) if v]
        for src in example_images(copy) + light:
            write_tree(self.root, {src: TINY_PNG})
        b.build(copy, self.root, layout="panels", mobile=False)
        r = run("node", REVIEW, os.path.join(self.root, "index.html"), "--widths", "1280",
                "--screens", "1440x900")
        with open(os.path.join(self.root, "review", "review.json")) as f:
            rep = json.load(f)
        self.assertEqual(rep["weight"]["hiddenLoaded"], [], "the light pictures wait for the switch")
        self.assertTrue(rep["switched"], "reviewed in light too")
        self.assertEqual(r.returncode, 0, r.stdout)


class ReviewSeesDocsTest(unittest.TestCase):
    def test_documented(self):
        with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as f:
            text = f.read()
        for word in ("--screens", "--budget", "both modes", "first screen"):
            self.assertIn(word, text)


if __name__ == "__main__":
    unittest.main()
