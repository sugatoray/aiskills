"""Tests for light versions of product shots: render.js --mode light, light colours in the
mockups, and shots that swap with the page's dark/light mode.

Run with the rest, from the repository root:
    python3 -m unittest discover -s skills/web/landing/rexify/tests -p 'test_*.py'
"""
import json
import os
import re
import tempfile
import unittest

from test_scripts import (  # noqa: E402
    MOCKUPS_DIR,
    RENDER,
    SKILL,
    example_copy,
    example_images,
    has_playwright,
    load,
    png_first_pixel,
    probe_page,
    run,
    write_tree,
    TINY_PNG,
)

HAS_PLAYWRIGHT = has_playwright()
LIGHT_MOCKUPS = ["terminal.html", "code-card.html", "flow.html", "macro.html"]


def luminance(rgb):
    r, g, b = [c / 255 for c in rgb[:3]]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


@unittest.skipUnless(HAS_PLAYWRIGHT, "needs Node, Playwright and Chromium")
class RenderModeTest(unittest.TestCase):
    PAGE = ("<!doctype html><style>body{margin:0;background:#000} .light body{background:#fff}</style>"
            "<body><script>window.setT=()=>{}</script></body>")

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.page = os.path.join(self.dir.name, "p.html")
        with open(self.page, "w") as f:
            f.write(self.PAGE)

    def tearDown(self):
        self.dir.cleanup()

    def still(self, *args):
        out = os.path.join(self.dir.name, "p.png")
        r = run("node", RENDER, self.page, "--width", "40", "--height", "20", "--out", out, *args)
        self.assertEqual(r.returncode, 0, r.stderr)
        return png_first_pixel(out)

    def test_dark_by_default(self):
        self.assertEqual(self.still()[:3], (0, 0, 0))

    def test_mode_light_sets_the_light_class(self):
        self.assertEqual(self.still("--mode", "light")[:3], (255, 255, 255))
        self.assertEqual(self.still("--mode", "light", "--at", "1")[:3], (255, 255, 255))

    def test_an_unknown_mode_is_refused(self):
        r = run("node", RENDER, self.page, "--mode", "sepia", "--out", os.path.join(self.dir.name, "x.png"))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--mode", r.stderr)


LIGHT_PROBE = """
const pick = (sel) => document.querySelector(sel);
const lum = (c) => { const m = c.match(/[\\d.]+/g).map(Number); return (0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2]) / 255; };
const read = () => { if (window.setT) window.setT(window.LOOP_START || 4);
  const text = [...document.querySelectorAll('pre, .items li, .row b, .target b, .pane b')].filter(e => e.offsetParent)[0]
    || document.body;
  return { text: lum(getComputedStyle(text).color), surface: lum(getComputedStyle(pick('.term, .card, .node, .plane') || document.body).backgroundColor) }; };
const dark = read(); document.documentElement.classList.add('light'); const light = read();
return { dark, light };
"""


@unittest.skipUnless(HAS_PLAYWRIGHT, "needs Node, Playwright and Chromium")
class LightMockupsTest(unittest.TestCase):
    def test_each_mockup_has_light_colours(self):
        for name in LIGHT_MOCKUPS:
            with self.subTest(name):
                r = probe_page(os.path.join(MOCKUPS_DIR, name), LIGHT_PROBE, 1600, 900)
                self.assertLess(r["dark"]["surface"], 0.25, "dark surfaces by default")
                self.assertGreater(r["light"]["surface"], 0.8, "light surfaces in light mode")
                self.assertLess(r["light"]["text"], 0.35, "dark ink on them")

    def test_mockups_document_it(self):
        for name in LIGHT_MOCKUPS:
            with open(os.path.join(MOCKUPS_DIR, name), encoding="utf-8") as f:
                self.assertIn("--mode light", f.read(), name)


def light_copy():
    copy = example_copy()
    copy["hero"]["image"].update({"light": "img/hero-light.png"})
    copy["walkthrough"]["media"] = {"src": "img/term.png", "video": "video/term.mp4", "alt": "A terminal",
                                    "light": "img/term-light.png", "light_video": "video/term-light.mp4"}
    copy["callout"]["image"]["light"] = "img/code-light.png"
    copy["fullbleed"]["image"].update({"video": "video/macro.mp4", "light": "img/wide-light.png",
                                       "light_video": "video/macro-light.mp4"})
    return copy


class LightShotMarkupTest(unittest.TestCase):
    def setUp(self):
        self.b = load("build_page")
        self.dir = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.dir.name, "landing")

    def tearDown(self):
        self.dir.cleanup()

    def build(self, copy, **kw):
        kw.setdefault("layout", "panels")
        self.b.build(copy, self.out, **kw)
        with open(os.path.join(self.out, "index.html"), encoding="utf-8") as f:
            return f.read()

    def test_a_shot_with_a_light_version_renders_both(self):
        page = self.build(light_copy(), mobile=False)
        self.assertRegex(page, r'class="pane__shot shot--dark"[^>]*src="img/hero.png"')
        self.assertRegex(page, r'class="pane__shot shot--light"[^>]*src="img/hero-light.png"')
        self.assertRegex(page, r'<video class="shot--dark"[^>]*src="video/term.mp4" poster="img/term.png"')
        self.assertRegex(page, r'<video class="shot--light"[^>]* data-src="video/term-light.mp4" data-poster="img/term-light.png"')
        self.assertRegex(page, r'class="callout__art shot--light"[^>]*src="img/code-light.png"')
        self.assertRegex(page, r'<video class="shot--light"[^>]* data-src="video/macro-light.mp4" data-poster="img/wide-light.png"')

    def test_a_shot_without_one_renders_once(self):
        # the switch script names the classes; the markup must not use them
        page = self.build(example_copy())
        self.assertNotRegex(page, r'class="[^"]*shot--(light|dark)')
        self.assertNotIn('src="True"', page, "the page-wide light flag never leaks into a shot")
        page = self.build(example_copy(), mode="light")
        self.assertNotRegex(page, r'class="[^"]*shot--light')
        self.assertNotIn('src="True"', page)

    def test_lint_checks_light_files(self):
        copy = light_copy()
        for src in example_images(copy):
            write_tree(self.out, {src: TINY_PNG})
        problems = self.b.lint(copy, self.out)
        self.assertTrue([p for p in problems if "video/term-light.mp4" in p], problems)

    def test_lint_asks_for_a_light_video_beside_a_video(self):
        copy = light_copy()
        del copy["walkthrough"]["media"]["light_video"]
        problems = self.b.lint(copy, self.out)
        self.assertTrue([p for p in problems if p.startswith("walkthrough.media") and "light_video" in p], problems)


@unittest.skipUnless(HAS_PLAYWRIGHT, "needs Node, Playwright and Chromium")
class LightShotSwapTest(unittest.TestCase):
    def setUp(self):
        self.b = load("build_page")
        self.dir = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.dir.name, "landing")

    def tearDown(self):
        self.dir.cleanup()

    def shown(self, mode):
        copy = light_copy()
        for src in example_images(copy):
            write_tree(self.out, {src: TINY_PNG})
        self.b.build(copy, self.out, layout="panels", mode=mode, mobile=False)
        return probe_page(os.path.join(self.out, "index.html"),
                          "return [...document.querySelectorAll('.shot--dark, .shot--light')]"
                          ".map(e => [e.className.includes('shot--light') ? 'light' : 'dark', getComputedStyle(e).display !== 'none']);",
                          1280, 800)

    def test_each_mode_shows_its_own(self):
        for mode in ("dark", "light"):
            with self.subTest(mode):
                pairs = self.shown(mode)
                self.assertTrue(pairs)
                for kind, visible in pairs:
                    self.assertEqual(visible, kind == mode, (mode, kind))


class DeferredVideoMarkupTest(unittest.TestCase):
    """The mode a page is not built in keeps its videos' addresses in data-src and
    data-poster, so nothing of them is fetched until the switch shows them."""

    def setUp(self):
        self.b = load("build_page")
        self.dir = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.dir.name, "landing")

    def tearDown(self):
        self.dir.cleanup()

    def videos(self, mode):
        self.b.build(light_copy(), self.out, layout="panels", mode=mode, mobile=False)
        with open(os.path.join(self.out, "index.html"), encoding="utf-8") as f:
            return re.findall(r"<video[^>]*>", f.read())

    def test_a_dark_page_defers_its_light_videos(self):
        for tag in self.videos("dark"):
            if "shot--light" in tag:
                self.assertNotRegex(tag, r'(?<![\w-])src=', tag)
                self.assertNotRegex(tag, r'(?<![\w-])poster=', tag)
                self.assertIn("data-src=", tag)
            else:
                self.assertRegex(tag, r'(?<![\w-])src="video/', tag)

    def test_a_light_page_defers_its_dark_videos(self):
        tags = self.videos("light")
        dark = [t for t in tags if "shot--dark" in t]
        self.assertTrue(dark)
        for tag in dark:
            self.assertNotRegex(tag, r'(?<![\w-])src=', tag)
            self.assertIn("data-src=", tag)
        for tag in tags:
            if "shot--light" in tag:
                self.assertRegex(tag, r'(?<![\w-])src="video/[^"]*-light.mp4"', tag)

    def test_videos_without_a_light_version_load_as_before(self):
        self.b.build(example_copy(), self.out, layout="panels")
        with open(os.path.join(self.out, "index.html"), encoding="utf-8") as f:
            page = f.read()
        self.assertNotIn("data-src=", page)


SWITCH_JS = """
const { chromium } = require('playwright');
(async () => { const b = await chromium.launch(); const ctx = await b.newContext({ viewport: { width: 1280, height: 800 } });
  const p = await ctx.newPage(); const url = 'file://' + process.argv[1];
  const state = () => p.evaluate(() => [...document.querySelectorAll('video.shot--dark, video.shot--light')].map(v => ({
    kind: v.classList.contains('shot--light') ? 'light' : 'dark', src: v.getAttribute('src') || '',
    poster: v.getAttribute('poster') || '', paused: v.paused, shown: getComputedStyle(v).display !== 'none' })));
  await p.goto(url); const loaded = await state();
  await p.click('[data-mode-switch]'); await p.waitForTimeout(100); const switched = await state();
  await p.reload(); await p.waitForTimeout(100); const revisit = await state();
  console.log(JSON.stringify({ loaded, switched, revisit })); await b.close(); })()
  .catch(e => { console.error(e); process.exit(1); });
"""


@unittest.skipUnless(HAS_PLAYWRIGHT, "needs Node, Playwright and Chromium")
class DeferredVideoSwitchTest(unittest.TestCase):
    def setUp(self):
        self.b = load("build_page")
        self.dir = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.dir.name, "landing")
        copy = light_copy()
        for src in example_images(copy):
            write_tree(self.out, {src: TINY_PNG})
        self.b.build(copy, self.out, layout="panels", mobile=False)
        r = run("node", "-e", SWITCH_JS, os.path.join(self.out, "index.html"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.s = json.loads(r.stdout)

    def tearDown(self):
        self.dir.cleanup()

    def test_only_the_shown_mode_has_its_videos(self):
        for v in self.s["loaded"]:
            self.assertEqual(bool(v["src"]), v["kind"] == "dark", v)

    def test_the_switch_loads_the_light_videos_and_pauses_the_dark(self):
        for v in self.s["switched"]:
            if v["kind"] == "light":
                self.assertTrue(v["shown"])
                self.assertRegex(v["src"], r"-light\.mp4$")
                self.assertTrue(v["poster"], "its poster comes with it")
            else:
                self.assertTrue(v["paused"], "the hidden video stops")

    def test_a_saved_light_choice_never_starts_the_dark_videos(self):
        for v in self.s["revisit"]:
            if v["kind"] == "dark":
                self.assertEqual(v["src"], "", "dropped before it plays")
            else:
                self.assertTrue(v["src"])


class LightDocsTest(unittest.TestCase):
    def test_lazy_loading_is_documented(self):
        with open(os.path.join(SKILL, "references", "panels.md"), encoding="utf-8") as f:
            self.assertIn("data-src", f.read())

    def test_documented(self):
        with open(os.path.join(SKILL, "references", "copy-format.md"), encoding="utf-8") as f:
            self.assertIn("light_video", f.read())
        with open(os.path.join(SKILL, "references", "rendering.md"), encoding="utf-8") as f:
            self.assertIn("--mode light", f.read())


if __name__ == "__main__":
    unittest.main()
