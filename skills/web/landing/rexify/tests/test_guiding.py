"""Tests for how rexify guides the person using it: a check of the tools before work starts
(doctor.py), reference pages taken for their feel only (reference.js), checkpoints with
pictures and plain words, and a project left clean (everything under the output folder).

Run with the rest, from the repository root:
    python3 -m unittest discover -s skills/web/landing/rexify/tests -p 'test_*.py'
"""
import http.server
import json
import os
import shutil
import socket
import sys
import tempfile
import threading
import unittest

from test_scripts import (  # noqa: E402
    RENDER, REVIEW, SKILL, example_copy, example_images, has_playwright, load, run, write_tree, TINY_PNG)

SCRIPTS = os.path.join(SKILL, "scripts")
DOCTOR = os.path.join(SCRIPTS, "doctor.py")
REFERENCE = os.path.join(SCRIPTS, "reference.js")


def skill_md():
    with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as f:
        return f.read()


class Server:
    """A local web page to stand in for a reference site."""

    def __init__(self, root):
        handler = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, directory=root, **k)  # noqa: E731
        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}/"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def closed_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return f"http://127.0.0.1:{port}/"


# -- 7. the tools check

class DoctorTest(unittest.TestCase):
    def setUp(self):
        self.d = load("doctor")
        self.dir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.dir.cleanup()

    def bare_path(self):
        """A PATH with Python and nothing else."""
        bin_ = os.path.join(self.dir.name, "bin")
        os.makedirs(bin_)
        os.symlink(sys.executable, os.path.join(bin_, "python3"))
        return bin_

    def test_every_check_says_what_it_means_and_how_to_fix_it(self):
        found = {c["name"]: c for c in self.d.check(path=self.bare_path())}
        for name in ("Python", "Node", "Playwright", "ffmpeg", "Pillow"):
            self.assertIn(name, found)
        self.assertTrue(found["Python"]["ok"])
        for name in ("Node", "ffmpeg"):
            self.assertFalse(found[name]["ok"])
            self.assertTrue(found[name]["fix"])
            self.assertTrue(found[name]["without"], "says what is skipped without it")
        self.assertIn("loop", found["ffmpeg"]["without"])
        self.assertIn("image", found["Node"]["without"])

    def test_references_are_checked(self):
        root = os.path.join(self.dir.name, "site")
        write_tree(root, {"index.html": "<p>hi</p>"})
        srv = Server(root)
        try:
            ok = self.d.check_url(srv.url)
        finally:
            srv.close()
        self.assertTrue(ok["ok"], ok)
        bad = self.d.check_url(closed_port())
        self.assertFalse(bad["ok"])
        self.assertIn("allow", bad["fix"])

    def test_command_line(self):
        env = dict(os.environ, PATH=self.bare_path())
        import subprocess
        r = subprocess.run([sys.executable, DOCTOR], env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("ffmpeg", r.stdout)
        self.assertIn("missing", r.stdout)
        r = subprocess.run([sys.executable, DOCTOR, "--strict"], env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 1, "Node is needed to render and review")
        r = subprocess.run([sys.executable, DOCTOR, "--json"], env=env, capture_output=True, text=True)
        self.assertIsInstance(json.loads(r.stdout), list)


# -- 9. reference pages

@unittest.skipUnless(has_playwright(), "needs Node, Playwright and Chromium")
class ReferenceTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.site = os.path.join(self.dir.name, "site")
        write_tree(self.site, {"index.html": "<!doctype html><html><head><title>Ref</title></head>"
                                             "<body style='margin:0;background:#123'><h1 style='color:#fff'>"
                                             "Their words</h1><div style='height:2000px'></div></body></html>"})
        self.out = os.path.join(self.dir.name, "landing", "reference")

    def tearDown(self):
        self.dir.cleanup()

    def test_it_keeps_pictures_and_notes_but_not_the_page(self):
        srv = Server(self.site)
        try:
            r = run("node", REFERENCE, srv.url, "--out-dir", self.out)
        finally:
            srv.close()
        self.assertEqual(r.returncode, 0, r.stderr)
        files = sorted(os.listdir(self.out))
        for f in ("first-1440.png", "full-1440.png", "first-390.png", "full-390.png", "NOTES.md"):
            self.assertIn(f, files)
        self.assertFalse([f for f in files if f.endswith((".html", ".txt", ".json"))], "no copy of their page")
        with open(os.path.join(self.out, "NOTES.md")) as f:
            notes = f.read()
        self.assertIn(srv.url, notes)
        self.assertIn("Borrow", notes)
        self.assertIn("Never", notes)
        self.assertNotIn("Their words", notes)

    def test_an_unreachable_page_is_explained(self):
        r = run("node", REFERENCE, closed_port(), "--out-dir", self.out)
        self.assertEqual(r.returncode, 1)
        self.assertIn("allow", r.stderr)

    def test_it_needs_an_out_dir(self):
        r = run("node", REFERENCE, "http://127.0.0.1:9/")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--out-dir", r.stderr)


# -- 8. a clean project

def tree(root):
    out = {}
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x != "__pycache__"]
        for f in files:
            p = os.path.join(d, f)
            out[os.path.relpath(p, root)] = os.path.getmtime(p)
    return out


@unittest.skipUnless(has_playwright(), "needs Node, Playwright and Chromium")
class CleanProjectTest(unittest.TestCase):
    """Every step writes under the output folder: nothing where it was run, nothing in the skill."""

    def test_the_whole_workflow_stays_in_its_folder(self):
        before = tree(SKILL)
        with tempfile.TemporaryDirectory() as d:
            repo, land, here = (os.path.join(d, x) for x in ("repo", "landing", "here"))
            os.makedirs(here)
            write_tree(repo, {"package.json": json.dumps({"name": "tidewatch", "description": "Logs.",
                                                          "bin": {"tidewatch": "cli.js", "tw": "cli.js"}}),
                              "README.md": "# Tidewatch\n\nLogs.\n"})
            copy = example_copy()
            for src in example_images(copy):
                write_tree(land, {src: TINY_PNG})
            with open(os.path.join(SKILL, "assets", "mockups", "wallpaper.html")) as f:
                write_tree(land, {"copy.json": json.dumps(copy), "mockups/wallpaper.html": f.read()})
            env = dict(os.environ, REXIFY_RECORD=os.path.join(land, "build.sh"))
            py = lambda name, *a: run("python3", os.path.join(SCRIPTS, name), *a, cwd=here)  # noqa: E731
            steps = [
                py("analyse_repo.py", repo, "--out", os.path.join(land, "facts.json")),
                py("persona.py", "--out", os.path.join(land, "persona.md")),
                py("interview.py", "start", os.path.join(land, "facts.json"), "--out", os.path.join(land, "answers.json")),
                py("interview.py", "accept", os.path.join(land, "answers.json")),
                run("node", RENDER, os.path.join(land, "mockups", "wallpaper.html"), "--width", "64", "--height", "32",
                    cwd=here),
                py("build_page.py", os.path.join(land, "copy.json"), "--out", land,
                   "--answers", os.path.join(land, "answers.json"), "--record", os.path.join(land, "build.sh")),
                run("node", REVIEW, os.path.join(land, "index.html"), "--widths", "1280", "--screens", "1280x720",
                    cwd=here),
                py("single_file.py", os.path.join(land, "index.html"), "--out", os.path.join(land, "one.html")),
                py("versions.py", "snapshot", land, "--note", "first round"),
            ]
            for r in steps:
                self.assertIn(r.returncode, (0, 1), r.stderr)  # review may find problems; it must not crash
            self.assertTrue(os.path.exists(os.path.join(land, "mockups", "wallpaper.png")),
                            "a render with no --out lands beside its mockup")
            self.assertEqual(os.listdir(here), [], "nothing is left where the steps were run")
            del env
        self.assertEqual(tree(SKILL), before, "nothing is written into the skill")


# -- 6. checkpoints and plain words

class GuidingDocsTest(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(SKILL, "references", "guiding.md"), encoding="utf-8") as f:
            self.guide = f.read()

    def test_three_checkpoints_with_pictures(self):
        for n, what in ((1, "pitch"), (2, "pictures"), (3, "first build")):
            self.assertIn(f"## Checkpoint {n}", self.guide)
        self.assertIn("versions.py sheet", self.guide)
        self.assertIn("screen-1440x900.png", self.guide)

    def test_plain_words_glossary(self):
        self.assertIn("## Plain words", self.guide)
        for term in ("poster", "data-shot", "--mobile=false", "panels", "cutout", "seam", "first screen"):
            self.assertIn(f"`{term}`", self.guide)

    def test_skill_md_points_to_it_and_states_the_rules(self):
        text = skill_md()
        self.assertIn("references/guiding.md", text)
        for rule in ("**Plain words.**", "**Keep the project clean.**", "**Never overwrite a round.**"):
            self.assertIn(rule, text)
        for tool in ("doctor.py", "reference.js", "versions.py snapshot", "Checkpoint 1", "Checkpoint 2", "Checkpoint 3"):
            self.assertIn(tool, text)
        self.assertLess(text.index("doctor.py"), text.index("analyse_repo.py REPO"), "check the tools first")


if __name__ == "__main__":
    unittest.main()
