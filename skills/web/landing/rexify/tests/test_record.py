"""Tests for the recorded process: render.js, build_page.py and single_file.py write each step
they take into landing/build.sh (--record FILE, or REXIFY_RECORD), so any page can be made
again exactly.

Run with the rest, from the repository root:
    python3 -m unittest discover -s skills/web/landing/rexify/tests -p 'test_*.py'
"""
import json
import os
import shutil
import tempfile
import unittest

from test_scripts import (  # noqa: E402
    RENDER, SKILL, example_copy, example_images, has_playwright, load, run, write_tree, TINY_PNG)

BUILD = os.path.join(SKILL, "scripts", "build_page.py")
SINGLE = os.path.join(SKILL, "scripts", "single_file.py")
MOCKUP = """<!doctype html><html><head><meta name="rexify:size" content="40x30">
<style>html,body{margin:0;background:#123}</style></head><body></body></html>"""


def steps(path):
    with open(path, encoding="utf-8") as f:
        return [l for l in f.read().splitlines() if l and not l.startswith(("#", "set ", "cd ", "REXIFY="))]


class RecordModuleTest(unittest.TestCase):
    def setUp(self):
        self.r = load("record")
        self.dir = tempfile.TemporaryDirectory()
        self.land = os.path.join(self.dir.name, "landing")
        os.makedirs(os.path.join(self.land, "img"))
        os.makedirs(os.path.join(self.land, "mockups"))
        self.file = os.path.join(self.land, "build.sh")

    def tearDown(self):
        self.dir.cleanup()

    def p(self, *parts):
        return os.path.join(self.land, *parts)

    def test_a_new_record_is_a_runnable_script(self):
        self.r.record(self.file, "node", "render.js", [self.p("mockups", "a.html"), "--out", self.p("img", "a.png")],
                      [self.p("img", "a.png")])
        with open(self.file) as f:
            text = f.read()
        self.assertTrue(text.startswith("#!/usr/bin/env bash\n"))
        self.assertIn("set -euo pipefail", text)
        self.assertIn('cd "$(dirname "$0")"', text)
        self.assertIn(f'REXIFY="${{REXIFY:-{SKILL}}}"', text)
        self.assertTrue(os.access(self.file, os.X_OK))
        self.assertEqual(steps(self.file),
                         ['node "$REXIFY/scripts/render.js" mockups/a.html --out img/a.png  # out: img/a.png'])

    def test_paths_inside_are_relative_and_outside_absolute(self):
        repo = os.path.join(self.dir.name, "repo")
        os.makedirs(repo)
        self.r.record(self.file, "python3", "build_page.py",
                      [self.p("copy.json"), "--out", self.land, "--repo", repo, "--mode", "dark", "--mobile=false"],
                      [self.p("index.html")])
        self.assertEqual(steps(self.file)[0],
                         f'python3 "$REXIFY/scripts/build_page.py" copy.json --out . --repo {repo} '
                         f'--mode dark --mobile=false  # out: index.html')

    def test_a_step_run_again_replaces_its_line(self):
        a, b = self.p("img", "a.png"), self.p("img", "b.png")
        self.r.record(self.file, "node", "render.js", [self.p("mockups", "a.html"), "--out", a], [a])
        self.r.record(self.file, "node", "render.js", [self.p("mockups", "b.html"), "--out", b], [b])
        self.r.record(self.file, "node", "render.js", [self.p("mockups", "a.html"), "--at", "2", "--out", a], [a])
        s = steps(self.file)
        self.assertEqual(len(s), 2)
        self.assertIn("--at 2", s[0], "replaced where it stood")
        self.assertIn("b.png", s[1])

    def test_renders_stay_before_the_build(self):
        self.r.record(self.file, "python3", "build_page.py", [self.p("copy.json"), "--out", self.land],
                      [self.p("index.html")])
        self.r.record(self.file, "python3", "single_file.py", [self.p("index.html"), "--out", self.p("one.html")],
                      [self.p("one.html")])
        a = self.p("img", "a.png")
        self.r.record(self.file, "node", "render.js", [self.p("mockups", "a.html"), "--out", a], [a])
        s = steps(self.file)
        self.assertIn("render.js", s[0])
        self.assertIn("build_page.py", s[1])
        self.assertIn("single_file.py", s[2])

    def test_odd_characters_are_quoted(self):
        a = self.p("img", "a b.png")
        self.r.record(self.file, "node", "render.js", [self.p("mockups", "a.html"), "--cutout", ".card .x", "--out", a], [a])
        self.assertIn("--cutout '.card .x' --out 'img/a b.png'", steps(self.file)[0])


class BuildRecordsTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.dir.name, "landing")
        copy = example_copy()
        for src in example_images(copy):
            write_tree(self.out, {src: TINY_PNG})
        self.copy = os.path.join(self.out, "copy.json")
        with open(self.copy, "w") as f:
            json.dump(copy, f)
        self.file = os.path.join(self.out, "build.sh")

    def tearDown(self):
        self.dir.cleanup()

    def test_build_page_records_itself(self):
        r = run("python3", BUILD, self.copy, "--out", self.out, "--layout", "panels", "--record", self.file)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(steps(self.file),
                         ['python3 "$REXIFY/scripts/build_page.py" copy.json --out . --layout panels  # out: index.html'])

    def test_the_environment_variable_records_too(self):
        env = dict(os.environ, REXIFY_RECORD=self.file)
        import subprocess
        r = subprocess.run(["python3", BUILD, self.copy, "--out", self.out], env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        r = subprocess.run(["python3", SINGLE, os.path.join(self.out, "index.html"), "--out",
                            os.path.join(self.out, "one.html")], env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        s = steps(self.file)
        self.assertEqual(len(s), 2)
        self.assertIn('single_file.py" index.html --out one.html  # out: one.html', s[1])


@unittest.skipUnless(has_playwright(), "needs Node, Playwright and Chromium")
class ReplayTest(unittest.TestCase):
    """What was recorded makes the same files again, run from anywhere."""

    def test_build_sh_makes_the_files_again(self):
        with tempfile.TemporaryDirectory() as d:
            land = os.path.join(d, "landing")
            write_tree(land, {"mockups/a.html": MOCKUP,
                              "index.html": '<!doctype html><html><body><img src="img/a.png" alt=""></body></html>'})
            rec = os.path.join(land, "build.sh")
            r = run("node", RENDER, os.path.join(land, "mockups", "a.html"), "--out",
                    os.path.join(land, "img", "a.png"), "--record", rec)
            self.assertEqual(r.returncode, 0, r.stderr)
            r = run("python3", SINGLE, os.path.join(land, "index.html"), "--out", os.path.join(land, "one.html"),
                    "--record", rec)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(len(steps(rec)), 2)
            os.remove(os.path.join(land, "img", "a.png"))
            os.remove(os.path.join(land, "one.html"))
            moved = os.path.join(d, "moved")
            shutil.move(land, moved)
            elsewhere = os.path.join(d, "elsewhere")
            os.makedirs(elsewhere)
            r = run("bash", os.path.join(moved, "build.sh"), cwd=elsewhere)
            self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
            self.assertTrue(os.path.exists(os.path.join(moved, "img", "a.png")))
            self.assertTrue(os.path.exists(os.path.join(moved, "one.html")))
            self.assertEqual(os.listdir(elsewhere), [])


class RecordDocsTest(unittest.TestCase):
    def test_documented(self):
        with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("REXIFY_RECORD", text)
        self.assertIn("landing/build.sh", text)


if __name__ == "__main__":
    unittest.main()
