"""Tests for the pptxdiff landing page example: its sources in src/ and the page it makes,
pptxdiff-landing.html. pptxdiff lives in its own repository, so the checks that read it
(the lint's sources, the capture and the full rebuild) run only with PPTXDIFF_REPO set to a
checkout of github.com/sugatoray/pptxdiff.

Run from the repository root:
    python3 -m unittest discover -s skills/web/landing/rexify/assets/examples/pptxdiff-landing/tests
    PPTXDIFF_REPO=../pptxdiff REXIFY_EXAMPLE_BUILD=1 python3 -m unittest discover -s ...  # with a rebuild
"""
import base64
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

EXAMPLE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.dirname(os.path.dirname(os.path.dirname(EXAMPLE)))
sys.path.insert(0, os.path.join(SKILL, "tests"))

from test_scripts import has_playwright, load, run, write_tree, TINY_PNG  # noqa: E402

SRC = os.path.join(EXAMPLE, "src")
PAGE = os.path.join(EXAMPLE, "pptxdiff-landing.html")
BUILD = os.path.join(SRC, "build.sh")
CAPTURE = os.path.join(SRC, "capture.js")
PPTXDIFF = os.environ.get("PPTXDIFF_REPO", "")
HAS_REPO = bool(PPTXDIFF) and os.path.isfile(os.path.join(PPTXDIFF, "src", "pptxdiff", "index.html"))
HAS_PLAYWRIGHT = has_playwright()
HAS_FFMPEG = bool(shutil.which("ffmpeg"))
LOCAL_REF = re.compile(r'''\b(?:src|poster|data-src|data-poster|href)="(?!data:|https?:|mailto:|#)[^"]+"''')
MEDIA_KEYS = ("src", "poster", "video", "light", "light_video")


def copy():
    with open(os.path.join(SRC, "copy.json"), encoding="utf-8") as f:
        return json.load(f)


def media(node):
    """Every image and video path copy.json names."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k in MEDIA_KEYS and isinstance(v, str) and v.startswith(("img/", "video/")):
                yield v
            else:
                yield from media(v)
    elif isinstance(node, list):
        for v in node:
            yield from media(v)


class SourcesTest(unittest.TestCase):
    """src/ holds everything the page is made from."""

    def setUp(self):
        with open(BUILD, encoding="utf-8") as f:
            self.script = f.read()

    def test_the_build_makes_every_file_the_copy_names(self):
        r = run("bash", BUILD, "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        writes = set(r.stdout.split())
        for path in sorted(set(media(copy()))):
            self.assertIn(path, writes, f"build.sh never writes {path}")

    def test_every_mockup_the_build_renders_is_in_src(self):
        named = set(re.findall(r"mockups/([\w-]+\.html)", self.script))
        self.assertTrue(named)
        for name in named:
            self.assertTrue(os.path.isfile(os.path.join(SRC, "mockups", name)), name)
        for name in os.listdir(os.path.join(SRC, "mockups")):
            self.assertIn(name, named, f"{name} is in src/mockups but never rendered")

    def test_the_build_is_strict_and_reads_the_answers(self):
        self.assertTrue(os.access(BUILD, os.X_OK))
        self.assertIn("set -euo pipefail", self.script)
        self.assertIn('--answers "$L/answers.json"', self.script)
        self.assertIn("capture.js", self.script)
        self.assertIn("single_file.py", self.script)

    def test_the_answers_are_all_given(self):
        interview = load("interview")
        path = os.path.join(SRC, "answers.json")
        self.assertEqual(interview.unanswered(path), [])
        options, open_keys = interview.build_options(path)
        self.assertEqual(options, {"layout": "panels", "mode": "dark", "switch": True, "mobile": False})

    def test_the_build_needs_the_repo(self):
        r = run("bash", BUILD, "--repo", os.path.join(EXAMPLE, "no-such-checkout"))
        self.assertEqual(r.returncode, 2)
        self.assertIn("--repo", r.stderr)

    def test_no_claim_of_an_unpublished_install(self):
        # the headless CLI is not published (pptxdiff's README)
        text = json.dumps(copy())
        self.assertNotIn("pptxdiff-cli", text)
        self.assertNotIn("pip install", text)


# the tap, sugatoray/homebrew-pptxdiff, is published: the two-line install pptxdiff's
# Homebrew docs give for it
HOMEBREW = "brew tap sugatoray/pptxdiff\nbrew install pptxdiff"
VSCODE = "https://marketplace.visualstudio.com/items?itemName=sugatoray.pptxdiff-vscode"


class MaturityTest(unittest.TestCase):
    """Batch mode is experimental and three-way merge is in beta: the page says so where it names them."""

    def test_the_highlights_carry_their_status(self):
        titles = [x["title"] for x in copy()["grid"]["highlights"]]
        self.assertIn("Batch mode (experimental)", titles)
        self.assertIn("Three-way merge (beta)", titles)


class InstallTest(unittest.TestCase):
    """Every way pptxdiff installs is on the page: npm, Homebrew, the VS Code extension, the file."""

    def test_the_walkthrough_installs_with_npm_homebrew_or_vs_code(self):
        steps = copy()["walkthrough"]["steps"]
        codes = [x["code"] for x in steps]
        self.assertEqual(codes, ["npx pptxdiff", "npm install -g pptxdiff", HOMEBREW, "pptxdiff: Open Diff Tool"])
        self.assertEqual(steps[2]["source"], "src/packages/pptxdiff-brew/README.md")
        self.assertNotIn("--formula", json.dumps(copy()))
        self.assertEqual(steps[3]["source"], "src/pptxdiff/docs-site/docs/vscode-extension.md")
        self.assertIn("VS Code", steps[3]["title"])
        # opening the file from a clone is not one of the ways the page offers
        self.assertNotIn("index.html", json.dumps(copy()["walkthrough"]))

    def test_the_walkthrough_says_how_the_extension_runs_and_links_it(self):
        w = copy()["walkthrough"]
        self.assertIn("Command Palette", w["lead"])
        self.assertIn(VSCODE, [x["href"] for x in w["links"]])

    def test_the_hero_links_each_platform(self):
        hrefs = {x["label"]: x.get("href") for x in copy()["hero"]["platforms"]}
        self.assertEqual(hrefs["VS Code"], VSCODE)
        self.assertEqual(hrefs["npm"], "https://www.npmjs.com/package/pptxdiff")
        self.assertEqual(hrefs["Homebrew"], "https://github.com/sugatoray/homebrew-pptxdiff")

    @unittest.skipUnless(HAS_REPO, "set PPTXDIFF_REPO to a pptxdiff checkout")
    def test_the_commands_are_the_docs_own(self):
        docs = os.path.join(PPTXDIFF, "src", "pptxdiff", "docs-site", "docs")
        with open(os.path.join(PPTXDIFF, "src", "packages", "pptxdiff-brew", "README.md"), encoding="utf-8") as f:
            self.assertIn(HOMEBREW, f.read())
        with open(os.path.join(docs, "vscode-extension.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("pptxdiff: Open Diff Tool", text)
        self.assertIn(VSCODE, text)

    def test_the_icon_is_the_projects_own(self):
        self.assertTrue(os.path.isfile(os.path.join(SRC, "icon.png")))


class IconCutTest(unittest.TestCase):
    """The icon is cut out along the outside of its orange border: no white corners."""

    @classmethod
    def setUpClass(cls):
        from PIL import Image
        cls.d = tempfile.mkdtemp()
        out = os.path.join(cls.d, "icon.png")
        r = run(sys.executable, os.path.join(SRC, "cut_icon.py"), os.path.join(SRC, "icon.png"), out)
        assert r.returncode == 0, r.stderr
        cls.im = Image.open(out).convert("RGBA")
        cls.src = Image.open(os.path.join(SRC, "icon.png")).convert("RGB")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.d, ignore_errors=True)

    def test_outside_the_border_is_transparent(self):
        w, h = self.im.size
        for xy in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (60, 60), (w - 60, h - 60), (w // 2, 2), (2, h // 2)):
            self.assertEqual(self.im.getpixel(xy)[3], 0, xy)

    def test_the_border_and_inside_are_kept(self):
        w, h = self.im.size
        self.assertEqual(self.im.getpixel((w // 2, h // 2)), self.src.getpixel((w // 2, h // 2)) + (255,))
        # across the left edge at mid height: transparent, then the orange border, opaque
        row = [self.im.getpixel((x, h // 2)) for x in range(0, w // 6)]
        border = [p for p in row if p[3] == 255 and p[0] > 180 and p[1] < 120 and p[2] < 90]
        self.assertGreater(len(border), 8)

    def test_the_build_uses_the_cut_icon(self):
        with open(BUILD, encoding="utf-8") as f:
            self.assertIn("cut_icon.py", f.read())


class AngledShotTest(unittest.TestCase):
    """The full-bleed panel: the real all-pairs view at a low angle, slides approved one by one."""

    def test_copy_names_the_loop_and_its_light_version(self):
        img = copy()["fullbleed"]["image"]
        self.assertEqual(img["video"], "video/pairs.mp4")
        self.assertEqual(img["light_video"], "video/pairs-light.mp4")
        self.assertEqual(img["src"], "img/pairs.png")
        self.assertIn("real", img["alt"])

    def test_the_angle_mockup_takes_a_picture_and_is_built_with(self):
        with open(os.path.join(SRC, "mockups", "angle.html"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("window.setShot", text)
        self.assertIn(":root.light", text)
        with open(BUILD, encoding="utf-8") as f:
            self.assertIn('--angle "$L/mockups/angle.html"', f.read())

    def test_capture_lists_the_loops(self):
        r = run("node", CAPTURE, "--out-dir", ".", "--dry-run")
        self.assertIn("video/pairs.mp4", r.stdout.split())
        self.assertIn("video/pairs-light.mp4", r.stdout.split())


GLIDE_JS = """
const { chromium } = require('playwright');
(async () => { const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1600, height: 700 } });
  await p.goto('file://' + process.argv[1]);
  const locked = await p.evaluate(() => getComputedStyle(document.getElementById('cam')).transform);
  const T = await p.evaluate(() => window.LOOP_SECONDS), G = await p.evaluate(() => window.GLIDE_SECONDS);
  const at = (t) => p.evaluate((t) => {
    window.setT(t);
    const cam = document.getElementById('cam'), veil = document.querySelector('.veil');
    return { t, pose: getComputedStyle(cam).transform, shot: window.shotAt(t),
             veil: Number(getComputedStyle(veil).opacity), focus: cam.style.getPropertyValue('--f') };
  }, t);
  const samples = [];
  for (let i = 0; i <= 200; i++) samples.push(await at(T * i / 200));
  console.log(JSON.stringify({ T, G, locked, samples, landing: [await at(T - G), await at(T - G + 1), await at(T - 1), await at(T - 1 / 30)] }));
  await b.close(); })().catch(e => { console.error(e); process.exit(1); });
"""


def numbers(matrix):
    return [float(x) for x in re.findall(r"-?[\d.]+(?:e-?\d+)?", matrix)]


def moved(a, b):
    return max(abs(x - y) for x, y in zip(numbers(a), numbers(b)))


@unittest.skipUnless(HAS_PLAYWRIGHT, "needs Node, Playwright and Chromium")
class GlideTest(unittest.TestCase):
    """The angle mockup's clock: one pass of the camera, which opens and closes on the poster."""

    @classmethod
    def setUpClass(cls):
        r = run("node", "-e", GLIDE_JS, os.path.join(SRC, "mockups", "angle.html"))
        assert r.returncode == 0, r.stderr
        cls.s = json.loads(r.stdout)
        cls.samples = cls.s["samples"][:-1]   # t in [0, T)

    def test_it_opens_on_the_settled_view_and_ends_where_it_begins(self):
        first = self.samples[0]
        self.assertLess(moved(first["pose"], self.s["locked"]), 1e-3)
        self.assertEqual((first["shot"], first["veil"]), (0, 0))
        last = self.s["landing"][-1]
        self.assertLess(moved(last["pose"], first["pose"]), 0.5)
        self.assertEqual((last["shot"], last["veil"]), (0, 0))

    def test_the_glide_in_is_slow_and_slows_into_the_landing(self):
        self.assertGreaterEqual(self.s["G"], 6)
        start, second, before, end = self.s["landing"]
        self.assertGreater(moved(start["pose"], second["pose"]), 5 * moved(before["pose"], end["pose"]))

    def test_the_pairs_are_approved_in_turn_and_the_reset_is_hidden(self):
        shots = [x["shot"] for x in self.samples]
        top = shots.index(4)
        self.assertEqual(shots[:top + 1], sorted(shots[:top + 1]))
        self.assertEqual(sorted(set(shots)), [0, 1, 2, 3, 4])
        # the shots go back to none approved only behind the veil
        for a, b in zip(self.samples, self.samples[1:]):
            if b["shot"] < a["shot"]:
                self.assertGreater(min(a["veil"], b["veil"]), 0.99)

    def test_the_camera_never_stops_while_the_pairs_are_approved(self):
        work = [x for x in self.samples if x["veil"] == 0 and x["t"] < self.s["T"] - self.s["G"]]
        for a, b in zip(work, work[1:]):
            self.assertGreater(moved(a["pose"], b["pose"]), 0, f"still between {a['t']:.2f}s and {b['t']:.2f}s")

    def test_the_focus_moves_to_each_pair(self):
        self.assertGreaterEqual(len({x["focus"] for x in self.samples if x["veil"] == 0}), 4)


class CaptureTest(unittest.TestCase):
    def test_dry_run_lists_the_app_shots(self):
        r = run("node", CAPTURE, "--out-dir", ".", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        for f in ("img/slides.png", "video/slides.mp4", "img/diffs-light.png", "img/pairs.png"):
            self.assertIn(f, r.stdout.split())

    def test_it_needs_the_repo(self):
        r = run("node", CAPTURE, "--out-dir", tempfile.gettempdir())
        self.assertEqual(r.returncode, 1)
        self.assertIn("--repo", r.stderr)


class CopyBuildsTest(unittest.TestCase):
    """copy.json builds with the skill's templates and lints clean."""

    def build(self, repo=None):
        b = load("build_page")
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "landing")
            write_tree(out, {p: TINY_PNG for p in media(copy())})
            write_tree(out, {"img/code.png": TINY_PNG, "img/code-light.png": TINY_PNG})
            b.build(copy(), out, layout="panels", mobile=False)
            problems = b.lint(copy(), out, repo=repo, mobile=False)
            with open(os.path.join(out, "index.html"), encoding="utf-8") as f:
                return problems, f.read()

    def test_it_builds_and_lints_clean(self):
        problems, page = self.build()
        self.assertEqual(problems, [])
        for section in ("hero", "features", "walkthrough", "fullbleed", "callout", "grid", "cta"):
            self.assertIn(f'data-section="{section}"', page)
        self.assertNotIn("pane--aside", page, "built with --mobile=false")
        self.assertIn('style="object-position: 62% 50%"', page, "the phone keeps the status tags")

    @unittest.skipUnless(HAS_REPO, "set PPTXDIFF_REPO to a checkout of sugatoray/pptxdiff")
    def test_every_source_is_in_the_pptxdiff_repo(self):
        problems, _ = self.build(repo=PPTXDIFF)
        self.assertEqual(problems, [])


class PageTest(unittest.TestCase):
    """pptxdiff-landing.html: the page as one file."""

    def setUp(self):
        with open(PAGE, encoding="utf-8") as f:
            self.page = f.read()

    def test_it_stands_alone(self):
        self.assertEqual(LOCAL_REF.findall(self.page), [])
        self.assertNotIn('rel="stylesheet"', self.page)

    def test_it_is_the_pptxdiff_page(self):
        self.assertIn("<title>pptxdiff", self.page)
        self.assertIn("npx pptxdiff", self.page)
        self.assertIn(copy()["hero"]["lead"], self.page)

    def test_it_keeps_the_switch_and_lazy_videos(self):
        self.assertIn("data-mode-switch", self.page)
        self.assertRegex(self.page, r'class="[^"]*shot--light"[^>]* data-src="data:video/mp4')

    def test_it_stays_small(self):
        self.assertLess(os.path.getsize(PAGE), 3 * 1024 * 1024)

    @unittest.skipUnless(HAS_FFMPEG, "needs ffmpeg")
    def test_the_full_width_loop_holds_the_glide_and_the_approvals(self):
        section = re.search(r'<section class="fullbleed".*?</section>', self.page, re.S).group(0)
        data = re.search(r'data:video/mp4;base64,([A-Za-z0-9+/=]+)', section).group(1)
        with tempfile.TemporaryDirectory() as d:
            mp4 = os.path.join(d, "pairs.mp4")
            with open(mp4, "wb") as f:
                f.write(base64.b64decode(data))
            r = run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4)
        # the approvals, the camera leaving, and the glide back in (over 6 s)
        self.assertGreater(float(r.stdout), 12)

    def test_it_is_left_out_of_the_npm_package(self):
        with open(os.path.join(SKILL, ".skillsignore"), encoding="utf-8") as f:
            self.assertIn("/assets/examples/pptxdiff-landing/pptxdiff-landing.html", f.read().split())


OPEN_JS = """
const { chromium } = require('playwright');
(async () => { const b = await chromium.launch(); const p = await (await b.newContext({ viewport: { width: 1280, height: 800 } })).newPage();
  const failed = [], errors = []; p.on('requestfailed', r => failed.push(r.url().slice(0, 60))); p.on('pageerror', e => errors.push(String(e)));
  await p.goto('file://' + process.argv[1]); await p.waitForTimeout(300);
  await p.click('[data-mode-switch]'); await p.waitForTimeout(300);
  const light = await p.evaluate(() => [...document.querySelectorAll('video.shot--light')].map(v => (v.getAttribute('src') || '').slice(0, 15)));
  console.log(JSON.stringify({ failed, errors, light })); await b.close(); })().catch(e => { console.error(e); process.exit(1); });
"""


@unittest.skipUnless(HAS_PLAYWRIGHT, "needs Node, Playwright and Chromium")
class PageBrowserTest(unittest.TestCase):
    def test_it_opens_and_switches_with_nothing_missing(self):
        r = run("node", "-e", OPEN_JS, PAGE)
        self.assertEqual(r.returncode, 0, r.stderr)
        s = json.loads(r.stdout)
        self.assertEqual(s["failed"], [])
        self.assertEqual(s["errors"], [])
        self.assertTrue(s["light"])
        for src in s["light"]:
            self.assertEqual(src, "data:video/mp4;")


@unittest.skipUnless(os.environ.get("REXIFY_EXAMPLE_BUILD") == "1" and HAS_REPO and HAS_PLAYWRIGHT and HAS_FFMPEG,
                     "set REXIFY_EXAMPLE_BUILD=1 and PPTXDIFF_REPO (needs Playwright and ffmpeg)")
class RebuildTest(unittest.TestCase):
    def test_build_sh_makes_the_page(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "pptxdiff-landing.html")
            r = run("bash", BUILD, "--repo", PPTXDIFF, "--work", os.path.join(d, "work"), "--out", out)
            self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
            self.assertIn("lint: clean", r.stdout)
            with open(out, encoding="utf-8") as f:
                page = f.read()
            self.assertEqual(LOCAL_REF.findall(page), [])
            self.assertIn(copy()["hero"]["lead"], page)


if __name__ == "__main__":
    unittest.main()
