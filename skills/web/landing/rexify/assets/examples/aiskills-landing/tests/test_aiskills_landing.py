"""Tests for the aiskills landing page example: its sources in src/ and the page it makes,
aiskills-landing.html.

Run from the repository root:
    python3 -m unittest discover -s skills/web/landing/rexify/assets/examples/aiskills-landing/tests

The full rebuild (render every shot and loop, build, fold into one file) takes minutes, so it
runs only with REXIFY_EXAMPLE_BUILD=1.
"""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

EXAMPLE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.dirname(os.path.dirname(os.path.dirname(EXAMPLE)))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(SKILL))))
sys.path.insert(0, os.path.join(SKILL, "tests"))

from test_scripts import has_playwright, load, run, write_tree, TINY_PNG  # noqa: E402

SRC = os.path.join(EXAMPLE, "src")
PAGE = os.path.join(EXAMPLE, "aiskills-landing.html")
BUILD = os.path.join(SRC, "build.sh")
PACKAGE = os.path.join(REPO, "src", "packages", "aiskills")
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

    def test_the_build_is_executable_and_strict(self):
        self.assertTrue(os.access(BUILD, os.X_OK))
        self.assertIn("set -euo pipefail", self.script)
        self.assertIn("--layout panels", self.script)
        self.assertIn("--mobile=false", self.script)
        self.assertIn("single_file.py", self.script)

    def test_commands_after_install_use_ais(self):
        text = json.dumps(copy())
        self.assertIn("npm install -g @sugatoray-ai/aiskills", text)
        self.assertNotRegex(text, r"\baiskills (install|groups|upgrade|list)\b")


class CopyBuildsTest(unittest.TestCase):
    """copy.json builds with the skill's templates and lints clean, its facts checked against
    the package it describes."""

    def test_it_builds_and_lints_clean(self):
        b = load("build_page")
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "landing")
            write_tree(out, {p: TINY_PNG for p in media(copy())})
            b.build(copy(), out, layout="panels", mobile=False)
            problems = b.lint(copy(), out, repo=PACKAGE, mobile=False)
            self.assertEqual(problems, [])
            with open(os.path.join(out, "index.html"), encoding="utf-8") as f:
                page = f.read()
            for section in ("hero", "features", "walkthrough", "fullbleed", "callout", "grid", "cta"):
                self.assertIn(f'data-section="{section}"', page)
            self.assertNotIn("pane--aside", page, "built with --mobile=false")


class PageTest(unittest.TestCase):
    """aiskills-landing.html: the page as one file."""

    def setUp(self):
        with open(PAGE, encoding="utf-8") as f:
            self.page = f.read()

    def test_it_stands_alone(self):
        self.assertEqual(LOCAL_REF.findall(self.page), [])
        self.assertNotIn('rel="stylesheet"', self.page)

    def test_it_is_the_aiskills_page(self):
        self.assertIn("<title>aiskills", self.page)
        self.assertIn("npm install -g @sugatoray-ai/aiskills", self.page)
        self.assertIn("ais install", self.page)

    def test_it_matches_its_copy(self):
        self.assertIn(copy()["hero"]["lead"], self.page)

    def test_it_keeps_the_switch_and_lazy_videos(self):
        self.assertIn("data-mode-switch", self.page)
        self.assertRegex(self.page, r'class="[^"]*shot--light"[^>]* data-src="data:video/mp4')

    def test_it_stays_small_enough_for_the_repo(self):
        self.assertLess(os.path.getsize(PAGE), 8 * 1024 * 1024)

    def test_it_is_left_out_of_the_npm_package(self):
        with open(os.path.join(SKILL, ".skillsignore"), encoding="utf-8") as f:
            self.assertIn("/assets/examples/aiskills-landing/aiskills-landing.html", f.read().split())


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


@unittest.skipUnless(os.environ.get("REXIFY_EXAMPLE_BUILD") == "1" and HAS_PLAYWRIGHT and HAS_FFMPEG,
                     "set REXIFY_EXAMPLE_BUILD=1 (needs Playwright and ffmpeg; takes minutes)")
class RebuildTest(unittest.TestCase):
    def test_build_sh_makes_the_page(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "aiskills-landing.html")
            r = run("bash", BUILD, "--work", os.path.join(d, "work"), "--out", out)
            self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
            self.assertIn("lint: clean", r.stdout)
            with open(out, encoding="utf-8") as f:
                page = f.read()
            self.assertEqual(LOCAL_REF.findall(page), [])
            self.assertIn(copy()["hero"]["lead"], page)
            self.assertLess(os.path.getsize(out), 8 * 1024 * 1024)


if __name__ == "__main__":
    unittest.main()
