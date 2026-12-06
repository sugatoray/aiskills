"""Tests for the rexify skill: its scripts, template, mockups and layout.

Run from the repository root:
    python3 -m unittest discover -s skills/web/landing/rexify/tests -p 'test_*.py'

Tests that need Node or Playwright are skipped when those are missing. The
render and review tests start headless Chromium (a few seconds each). No test
needs a GPU: the Sandom path is only checked for its fallback to Playwright.
"""
import importlib.util
import json
import os
import re
import shutil
import struct
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
SCRIPTS = os.path.join(SKILL, "scripts")
ASSETS = os.path.join(SKILL, "assets")
TEMPLATE_DIR = os.path.join(ASSETS, "template")
MOCKUPS_DIR = os.path.join(ASSETS, "mockups")
EXAMPLE_COPY = os.path.join(ASSETS, "examples", "copy.example.json")


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPTS, f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def has_node():
    return bool(shutil.which("node"))


def has_playwright():
    if not has_node():
        return False
    # A browser binary must actually launch; the package alone is not enough.
    probe = (
        "require('playwright').chromium.launch()"
        ".then(b => b.close()).catch(() => process.exit(1))"
    )
    try:
        r = subprocess.run(["node", "-e", probe], capture_output=True, timeout=60)
    except subprocess.TimeoutExpired:
        return False
    return r.returncode == 0


def run(*args, cwd=None):
    return subprocess.run(list(args), cwd=cwd, capture_output=True, text=True)


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    assert head[:8] == b"\x89PNG\r\n\x1a\n", f"{path} is not a PNG"
    return struct.unpack(">II", head[16:24])


def png_first_pixel(path):
    """RGBA (or RGB) of the top-left pixel. Any PNG filter leaves the first pixel raw."""
    import zlib
    with open(path, "rb") as f:
        data = f.read()
    pos, idat, ctype = 8, b"", None
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        chunk = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            ctype = chunk[9]
        elif kind == b"IDAT":
            idat += chunk
        pos += 12 + length
    raw = zlib.decompress(idat)
    channels = {2: 3, 6: 4}[ctype]
    return tuple(raw[1:1 + channels])


def write_tree(root, files):
    for rel, content in files.items():
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        mode = "wb" if isinstance(content, bytes) else "w"
        with open(path, mode) as f:
            f.write(content)


# A visibly fictional project used as the repo to analyse.
TINY_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
    b"\x00\x00\x00\rIDATx\x9cc\xf8\xff\xff?\x00\x05\xfe\x02\xfe\xa7V\xbd\xfa\x00\x00\x00\x00IEND\xaeB`\x82"
)

NODE_REPO = {
    "package.json": json.dumps({
        "name": "tidewatch",
        "version": "0.3.1",
        "description": "Watch log folders and stream the lines that matter.",
        "license": "MIT",
        "bin": {"tidewatch": "bin/tidewatch.js"},
        "repository": {"type": "git", "url": "https://example.com/tidewatch.git"},
        "homepage": "https://example.com/tidewatch",
    }),
    "README.md": (
        "# Tidewatch\n\n"
        "[![build](https://example.com/badge.svg)](https://example.com/ci)\n\n"
        "Tidewatch follows log folders and shows only the lines you care about.\n"
        "It runs on any machine with Node 20.\n\n"
        "## Install\n\n```bash\nnpm install -g tidewatch\n```\n\n"
        "## Usage\n\n```console\n$ tidewatch watch ./logs --match error\n$ tidewatch replay ./logs/app.log\n```\n"
    ),
    "bin/tidewatch.js": "#!/usr/bin/env node\nconsole.log('tidewatch');\n",
    "tsconfig.json": "{}\n",
    ".github/workflows/release.yml": (
        "jobs:\n  build:\n    strategy:\n      matrix:\n"
        "        os: [ubuntu-latest, macos-latest, windows-latest]\n"
        "    runs-on: ${{ matrix.os }}\n"
    ),
    "docs/screenshot.png": TINY_PNG,
    "node_modules/leftpad/screen.png": TINY_PNG,
}

PY_REPO = {
    "pyproject.toml": (
        "[project]\nname = \"pebblekit\"\ndescription = \"Small helpers for tidy data files.\"\n"
        "license = \"Apache-2.0\"\n\n[project.scripts]\npebble = \"pebblekit.cli:main\"\n"
    ),
    "README.md": "# Pebblekit\n\nPebblekit reads and writes tidy data files.\n",
}


class AnalyseNodeRepoTest(unittest.TestCase):
    def setUp(self):
        self.a = load("analyse_repo")
        self.dir = tempfile.TemporaryDirectory()
        self.repo = self.dir.name
        write_tree(self.repo, NODE_REPO)
        self.facts = self.a.analyse(self.repo)

    def tearDown(self):
        self.dir.cleanup()

    def values(self, key):
        return [e["value"] for e in self.facts[key]]

    def test_name_description_license_from_package_json(self):
        self.assertEqual(self.facts["name"], {"value": "tidewatch", "source": "package.json"})
        self.assertEqual(self.facts["description"]["value"], "Watch log folders and stream the lines that matter.")
        self.assertEqual(self.facts["license"]["value"], "MIT")
        self.assertEqual(self.facts["repository"]["value"], "https://example.com/tidewatch.git")
        self.assertEqual(self.facts["homepage"]["value"], "https://example.com/tidewatch")

    def test_command_and_install_from_bin(self):
        self.assertEqual(self.values("commands"), ["tidewatch"])
        self.assertIn("npm install -g tidewatch", self.values("install"))

    def test_readme_title_and_intro_skip_badges(self):
        self.assertEqual(self.facts["readme_title"]["value"], "Tidewatch")
        self.assertEqual(
            self.facts["readme_intro"]["value"],
            "Tidewatch follows log folders and shows only the lines you care about. It runs on any machine with Node 20.",
        )
        self.assertEqual(self.facts["readme_intro"]["source"], "README.md")

    def test_code_examples_from_readme_without_prompt(self):
        self.assertEqual(
            self.values("code_examples"),
            ["npm install -g tidewatch", "tidewatch watch ./logs --match error", "tidewatch replay ./logs/app.log"],
        )

    def test_platforms_from_workflow_matrix(self):
        self.assertEqual(self.values("platforms"), ["Linux", "macOS", "Windows"])
        self.assertEqual(self.facts["platforms"][0]["source"], ".github/workflows/release.yml")

    def test_languages(self):
        self.assertEqual(self.values("languages"), ["JavaScript", "TypeScript"])

    def test_screenshots_found_and_node_modules_skipped(self):
        self.assertEqual(self.values("screenshots"), ["docs/screenshot.png"])

    def test_every_source_exists(self):
        self.assertEqual(self.a.validate_facts(self.facts, self.repo), [])

    def test_validate_reports_a_missing_source(self):
        self.facts["name"]["source"] = "nope.json"
        problems = self.a.validate_facts(self.facts, self.repo)
        self.assertEqual(len(problems), 1)
        self.assertIn("nope.json", problems[0])

    def test_cli_writes_json(self):
        out = os.path.join(self.repo, "facts.json")
        self.assertEqual(self.a.main([self.repo, "--out", out]), 0)
        with open(out) as f:
            self.assertEqual(json.load(f)["name"]["value"], "tidewatch")


class AnalysePythonRepoTest(unittest.TestCase):
    def setUp(self):
        self.a = load("analyse_repo")
        self.dir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.dir.cleanup()

    def test_pyproject_name_scripts_install(self):
        write_tree(self.dir.name, PY_REPO)
        facts = self.a.analyse(self.dir.name)
        self.assertEqual(facts["name"], {"value": "pebblekit", "source": "pyproject.toml"})
        self.assertEqual(facts["description"]["value"], "Small helpers for tidy data files.")
        self.assertEqual(facts["license"]["value"], "Apache-2.0")
        self.assertEqual([e["value"] for e in facts["commands"]], ["pebble"])
        self.assertIn("pip install pebblekit", [e["value"] for e in facts["install"]])
        self.assertEqual([e["value"] for e in facts["languages"]], ["Python"])

    def test_no_manifest_falls_back_to_folder_name(self):
        repo = os.path.join(self.dir.name, "quiet-otter")
        os.makedirs(repo)
        facts = self.a.analyse(repo)
        self.assertEqual(facts["name"], {"value": "quiet-otter", "source": "."})
        self.assertEqual(self.a.validate_facts(facts, repo), [])


class TemplateTest(unittest.TestCase):
    def setUp(self):
        self.b = load("build_page")

    def test_escapes_by_default(self):
        self.assertEqual(self.b.render_template("<p>{{x}}</p>", {"x": "<b>&"}), "<p>&lt;b&gt;&amp;</p>")

    def test_triple_braces_are_raw(self):
        self.assertEqual(self.b.render_template("{{{x}}}", {"x": "<b>"}), "<b>")

    def test_loops_over_lists_with_parent_lookup(self):
        out = self.b.render_template("{{#items}}[{{name}}-{{sep}}]{{/items}}", {"items": [{"name": "a"}, {"name": "b"}], "sep": "s"})
        self.assertEqual(out, "[a-s][b-s]")

    def test_dotted_keys(self):
        self.assertEqual(self.b.render_template("{{a.b}}", {"a": {"b": "x"}}), "x")

    def test_falsy_section_is_skipped_and_inverted_shown(self):
        tpl = "{{#on}}yes{{/on}}{{^on}}no{{/on}}"
        self.assertEqual(self.b.render_template(tpl, {"on": []}), "no")
        self.assertEqual(self.b.render_template(tpl, {"on": {"k": 1}}), "yes")

    def test_missing_key_renders_empty(self):
        self.assertEqual(self.b.render_template("a{{nope}}b", {}), "ab")


def example_copy():
    with open(EXAMPLE_COPY, encoding="utf-8") as f:
        return json.load(f)


def example_images(copy):
    """Every image path the copy points at."""
    found = []

    def walk(node):
        if isinstance(node, dict):
            for k, v in node.items():
                if k in ("src", "poster", "video") and isinstance(v, str):
                    found.append(v)
                else:
                    walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(copy)
    return found


class BuildPageTest(unittest.TestCase):
    def setUp(self):
        self.b = load("build_page")
        self.dir = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.dir.name, "landing")
        self.repo = os.path.join(self.dir.name, "repo")
        write_tree(self.repo, NODE_REPO)

    def tearDown(self):
        self.dir.cleanup()

    def minimal(self):
        return {
            "name": "Tidewatch",
            "tagline": "Log folders, minus the noise.",
            "hero": {"headline": "Logs without the noise", "primary": {"label": "Install", "href": "#install"}},
        }

    def read_index(self):
        with open(os.path.join(self.out, "index.html"), encoding="utf-8") as f:
            return f.read()

    def test_every_section_has_a_partial(self):
        for name in self.b.SECTION_ORDER:
            self.assertTrue(os.path.exists(os.path.join(TEMPLATE_DIR, "sections", f"{name}.html")), name)

    def test_section_order_follows_the_page_structure(self):
        self.assertEqual(self.b.SECTION_ORDER, [
            "nav", "hero", "intro", "features", "walkthrough", "fullbleed",
            "platforms", "callout", "showcase", "grid", "cta", "footer",
        ])

    def test_minimal_copy_builds_required_sections_only(self):
        sections = self.b.build(self.minimal(), self.out)
        self.assertEqual(sections, ["nav", "hero", "cta", "footer"])
        html = self.read_index()
        self.assertIn("Logs without the noise", html)
        self.assertEqual(html.count('href="#install"'), 2, "hero and closing CTA share the primary button")
        self.assertTrue(os.path.exists(os.path.join(self.out, "styles.css")))

    def test_full_example_renders_every_section_in_order(self):
        sections = self.b.build(example_copy(), self.out)
        self.assertEqual(sections, self.b.SECTION_ORDER)
        html = self.read_index()
        positions = [html.index(f'data-section="{s}"') for s in sections]
        self.assertEqual(positions, sorted(positions))

    def test_missing_headline_is_an_error(self):
        copy = self.minimal()
        del copy["hero"]["headline"]
        with self.assertRaises(ValueError):
            self.b.build(copy, self.out)

    def test_missing_primary_button_is_an_error(self):
        copy = self.minimal()
        del copy["hero"]["primary"]
        with self.assertRaises(ValueError):
            self.b.build(copy, self.out)

    def test_copy_is_escaped(self):
        copy = self.minimal()
        copy["hero"]["headline"] = "<script>x</script>"
        self.b.build(copy, self.out)
        html = self.read_index()
        self.assertNotIn("<script>x", html)
        self.assertIn("&lt;script&gt;x", html)

    def test_meta_tags(self):
        copy = self.minimal()
        copy["hero"]["image"] = {"src": "img/hero.png", "alt": "Tidewatch window"}
        self.b.build(copy, self.out)
        html = self.read_index()
        self.assertIn("<title>Tidewatch: Log folders, minus the noise.</title>", html)
        self.assertIn('<meta name="description" content="Log folders, minus the noise.">', html)
        self.assertIn('<meta property="og:image" content="img/hero.png">', html)

    def test_accent_is_applied(self):
        copy = self.minimal()
        copy["theme"] = {"accent": "#6ee7b7"}
        self.b.build(copy, self.out)
        with open(os.path.join(self.out, "styles.css")) as f:
            self.assertIn("--accent: #6ee7b7;", f.read())

    def test_invalid_accent_is_rejected(self):
        copy = self.minimal()
        copy["theme"] = {"accent": "red;} body{display:none"}
        with self.assertRaises(ValueError):
            self.b.build(copy, self.out)

    def test_page_is_self_contained(self):
        self.b.build(example_copy(), self.out)
        html = self.read_index()
        self.assertNotRegex(html, r'<(script|link)[^>]+(src|href)="https?://', "no outside scripts or styles")
        self.assertIn('<link rel="stylesheet" href="styles.css">', html)

    def lint(self, copy, repo=None):
        os.makedirs(self.out, exist_ok=True)
        return self.b.lint(copy, self.out, repo)

    def test_lint_clean_example_with_images(self):
        copy = example_copy()
        for src in example_images(copy):
            write_tree(self.out, {src: TINY_PNG})
        self.assertEqual(self.lint(copy, self.repo), [])

    def test_lint_long_headline(self):
        copy = self.minimal()
        copy["hero"]["headline"] = "one two three four five six seven eight nine"
        self.assertTrue(any("headline" in p for p in self.lint(copy)))

    def test_lint_long_block(self):
        copy = self.minimal()
        copy["intro"] = {"title": "Why", "body": " ".join(["word"] * 70)}
        self.assertTrue(any("intro.body" in p and "70 words" in p for p in self.lint(copy)))

    def test_lint_banned_words(self):
        copy = self.minimal()
        copy["hero"]["lead"] = "A seamless, blazing fast watcher."
        problems = self.lint(copy)
        self.assertTrue(any("seamless" in p for p in problems))
        self.assertTrue(any("blazing" in p for p in problems))

    def test_lint_claim_without_source(self):
        copy = self.minimal()
        copy["features"] = {"title": "F", "items": [{"title": "Fast", "body": "Reads quickly."}]}
        self.assertTrue(any("features.items[0]" in p and "source" in p for p in self.lint(copy)))

    def test_lint_source_not_in_repo(self):
        copy = self.minimal()
        copy["features"] = {"title": "F", "items": [{"title": "Fast", "body": "Reads.", "source": "src/missing.ts:12"}]}
        self.assertTrue(any("src/missing.ts" in p for p in self.lint(copy, self.repo)))

    def test_lint_source_with_line_number_is_found(self):
        copy = self.minimal()
        copy["features"] = {"title": "F", "items": [{"title": "Fast", "body": "Reads.", "source": "README.md:7"}]}
        self.assertEqual(self.lint(copy, self.repo), [])

    def test_lint_missing_image(self):
        copy = self.minimal()
        copy["hero"]["image"] = {"src": "img/hero.png", "alt": "x"}
        self.assertTrue(any("img/hero.png" in p for p in self.lint(copy)))

    def test_lint_image_without_alt(self):
        copy = self.minimal()
        copy["hero"]["image"] = {"src": "img/hero.png"}
        write_tree(self.out, {"img/hero.png": TINY_PNG})
        self.assertTrue(any("alt" in p for p in self.lint(copy)))

    def test_cli_strict_fails_on_problems(self):
        path = os.path.join(self.dir.name, "copy.json")
        copy = self.minimal()
        copy["hero"]["lead"] = "A seamless watcher."
        with open(path, "w") as f:
            json.dump(copy, f)
        self.assertEqual(self.b.main([path, "--out", self.out]), 0)
        self.assertEqual(self.b.main([path, "--out", self.out, "--strict"]), 1)


class DepthBuildTest(unittest.TestCase):
    """--depth: a 3D layer (depth.css, depth.js) and layered hero, deck and callout markup."""

    def setUp(self):
        self.b = load("build_page")
        self.dir = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.dir.name, "landing")

    def tearDown(self):
        self.dir.cleanup()

    def index(self):
        with open(os.path.join(self.out, "index.html"), encoding="utf-8") as f:
            return f.read()

    def test_off_by_default(self):
        self.b.build(example_copy(), self.out)
        html = self.index()
        self.assertNotIn("depth.css", html)
        self.assertNotIn("depth.js", html)
        self.assertNotIn("data-depth", html)
        self.assertFalse(os.path.exists(os.path.join(self.out, "depth.css")))
        self.assertFalse(os.path.exists(os.path.join(self.out, "depth.js")))

    def test_flat_page_shows_the_deck_centre_and_no_layers(self):
        copy = example_copy()
        del copy["fullbleed"]["image"]
        self.b.build(copy, self.out)
        html = self.index()
        section = re.search(r'<section class="fullbleed".*?</section>', html, re.S).group(0)
        self.assertIn(copy["fullbleed"]["deck"][1]["src"], section)
        self.assertNotIn(copy["fullbleed"]["deck"][0]["src"], section)
        self.assertNotIn("data-depth", section)
        self.assertNotIn(copy["hero"]["panel"]["src"], html)
        self.assertNotIn(copy["hero"]["badge"]["src"], html)

    def test_writes_and_links_the_depth_files(self):
        self.b.build(example_copy(), self.out, depth=True)
        html = self.index()
        for name in ("depth.css", "depth.js"):
            self.assertTrue(os.path.exists(os.path.join(self.out, name)), name)
        self.assertIn('<link rel="stylesheet" href="depth.css">', html)
        self.assertIn('<script src="depth.js"></script>', html)
        self.assertRegex(html, r'<body class="depth">')

    def test_hero_is_a_layered_rig(self):
        copy = example_copy()
        self.b.build(copy, self.out, depth=True)
        html = self.index()
        self.assertIn('data-depth="hero"', html)
        rig = re.search(r'<div class="rig">(.*?)</div>', html, re.S).group(1)
        self.assertIn(f'class="layer layer--main" src="{copy["hero"]["image"]["src"]}"', rig)
        self.assertIn(f'class="layer layer--panel" src="{copy["hero"]["panel"]["src"]}"', rig)
        self.assertIn(f'class="layer layer--badge" src="{copy["hero"]["badge"]["src"]}"', rig)

    def test_hero_main_layer_has_a_soft_focus_twin(self):
        copy = example_copy()
        self.b.build(copy, self.out, depth=True)
        rig = re.search(r'<div class="rig">(.*?)</div>', self.index(), re.S).group(1)
        self.assertIn(f'<img class="layer layer--soft" src="{copy["hero"]["image"]["src"]}" alt="" aria-hidden="true">', rig)
        self.assertLess(rig.index("layer--soft"), rig.index("layer--main"), "the soft twin sits behind the sharp layer")
        with open(os.path.join(self.out, "depth.css"), encoding="utf-8") as f:
            css = f.read()
        self.assertRegex(css, r"\.layer--soft\s*\{[^}]*filter:\s*blur\(")
        self.assertRegex(css, r"\.layer--main\s*\{[^}]*mask-image:[^}]*var\(--p", "focus clears as the rig stands up")

    def test_flat_hero_has_no_soft_twin(self):
        self.b.build(example_copy(), self.out)
        self.assertNotIn("layer--soft", self.index())

    def test_deck_fans_three_images(self):
        copy = example_copy()
        self.b.build(copy, self.out, depth=True)
        html = self.index()
        for side, item in zip("lcr", copy["fullbleed"]["deck"]):
            self.assertIn(f'class="deck__item deck__item--{side}" src="{item["src"]}"', html)
        self.assertRegex(html, r'class="fullbleed deck"[^>]*data-depth')

    def test_deck_needs_three_images(self):
        copy = example_copy()
        copy["fullbleed"]["deck"] = copy["fullbleed"]["deck"][:2]
        with self.assertRaises(ValueError):
            self.b.build(copy, self.out, depth=True)

    def test_callout_art_stands_in_a_scene(self):
        self.b.build(example_copy(), self.out, depth=True)
        self.assertRegex(self.index(), r'<div class="callout__scene" data-depth>.*?class="callout__art"')

    def test_depth_files_load_nothing_from_the_network(self):
        for name in ("depth.css", "depth.js"):
            with open(os.path.join(TEMPLATE_DIR, name), encoding="utf-8") as f:
                self.assertNotRegex(f.read(), r"https?://|@import", name)

    def test_phones_get_flat_layers_not_3d(self):
        """A big image shrunk on a 3D plane loses its smoothing, so text breaks up on phones.
        Below 760px the layers stay 2D: no rotateX, translateZ or rotateY, and no focus blur."""
        with open(os.path.join(TEMPLATE_DIR, "depth.css"), encoding="utf-8") as f:
            css = f.read()
        m = re.search(r"@media \(max-width: 760px\) \{(.*?)\n\}", css, re.S)
        self.assertIsNotNone(m, "a small-screen block")
        small = m.group(1)
        self.assertRegex(small, r"\.rig\s*\{[^}]*transform:\s*none")
        self.assertRegex(small, r"\.layer--soft\s*\{[^}]*display:\s*none")
        self.assertRegex(small, r"\.layer--main\s*\{[^}]*mask-image:\s*none")
        self.assertNotRegex(small, r"rotateX|rotateY|translateZ", "only 2D transforms on phones")

    def test_depth_respects_reduced_motion(self):
        with open(os.path.join(TEMPLATE_DIR, "depth.css"), encoding="utf-8") as f:
            self.assertIn("prefers-reduced-motion", f.read())
        with open(os.path.join(TEMPLATE_DIR, "depth.js"), encoding="utf-8") as f:
            self.assertIn("prefers-reduced-motion", f.read())

    def test_lint_checks_the_layer_images(self):
        copy = example_copy()
        os.makedirs(self.out, exist_ok=True)
        problems = self.b.lint(copy, self.out)
        for src in (copy["hero"]["panel"]["src"], copy["hero"]["badge"]["src"], copy["fullbleed"]["deck"][0]["src"]):
            self.assertTrue(any(src in p for p in problems), src)

    def test_cli_flag(self):
        path = os.path.join(self.dir.name, "copy.json")
        with open(path, "w") as f:
            json.dump(example_copy(), f)
        self.assertEqual(self.b.main([path, "--out", self.out, "--depth"]), 0)
        self.assertIn("depth.js", self.index())


class PanelsLayoutTest(unittest.TestCase):
    """--layout panels: a light page of rounded panels, with a three-pane hero."""

    def setUp(self):
        self.b = load("build_page")
        self.dir = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.dir.name, "landing")

    def tearDown(self):
        self.dir.cleanup()

    def index(self):
        with open(os.path.join(self.out, "index.html"), encoding="utf-8") as f:
            return f.read()

    def hero(self):
        html_ = self.index()
        return html_[html_.index('data-section="hero"'):html_.index('data-section="intro"')]

    def test_stack_is_the_default(self):
        self.b.build(example_copy(), self.out)
        self.assertFalse(os.path.exists(os.path.join(self.out, "panels.css")))
        self.assertNotIn("panels", re.search(r"<body[^>]*>", self.index()).group(0))
        self.assertNotIn("pane--pitch", self.index())

    def test_writes_and_links_panels_css(self):
        self.b.build(example_copy(), self.out, layout="panels")
        self.assertTrue(os.path.exists(os.path.join(self.out, "panels.css")))
        page = self.index()
        self.assertLess(page.index('href="styles.css"'), page.index('href="panels.css"'), "panels.css comes after styles.css")
        self.assertRegex(re.search(r"<body[^>]*>", page).group(0), r'class="panels(\s|")')

    def test_stack_rebuild_removes_panels_css(self):
        self.b.build(example_copy(), self.out, layout="panels")
        self.b.build(example_copy(), self.out)
        self.assertFalse(os.path.exists(os.path.join(self.out, "panels.css")))

    def test_hero_is_three_panes(self):
        self.b.build(example_copy(), self.out, layout="panels")
        hero = self.hero()
        for pane in ("pane--pitch", "pane--stage", "pane--aside"):
            self.assertIn(pane, hero)
        stage = hero[hero.index("pane--stage"):hero.index("pane--aside")]
        self.assertIn('src="img/hero.png"', stage)
        self.assertIn('src="img/wallpaper.png"', stage)
        self.assertIn('src="img/phone.png"', hero[hero.index("pane--aside"):])

    def test_pitch_carries_the_icon_headline_and_buttons(self):
        self.b.build(example_copy(), self.out, layout="panels")
        hero = self.hero()
        pitch = hero[hero.index("pane--pitch"):hero.index("pane--stage")]
        self.assertIn('src="img/icon.png"', pitch, "the cta icon stands in when hero.icon is not set")
        self.assertIn('<span class="dim">Nothing else.</span>', pitch)
        self.assertIn("btn--primary", pitch)

    def test_hero_icon_wins_over_the_cta_icon(self):
        copy = example_copy()
        copy["hero"]["icon"] = {"src": "img/badge.png", "alt": ""}
        self.b.build(copy, self.out, layout="panels")
        hero = self.hero()
        self.assertIn('src="img/badge.png"', hero[hero.index("pane--pitch"):hero.index("pane--stage")])

    def test_hero_without_device_has_two_panes(self):
        copy = example_copy()
        del copy["hero"]["device"]
        self.b.build(copy, self.out, layout="panels")
        self.assertNotIn("pane--aside", self.hero())

    def test_hero_image_can_play_a_video(self):
        copy = example_copy()
        copy["hero"]["image"]["video"] = "video/hero.mp4"
        self.b.build(copy, self.out, layout="panels")
        self.assertRegex(self.hero(), r'<video[^>]*src="video/hero.mp4"[^>]*poster="img/hero.png"')

    def test_panels_and_depth_do_not_mix(self):
        with self.assertRaisesRegex(ValueError, "panels"):
            self.b.build(example_copy(), self.out, layout="panels", depth=True)

    def test_unknown_layout_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "layout"):
            self.b.build(example_copy(), self.out, layout="grid")

    def body(self):
        return re.search(r"<body[^>]*>", self.index()).group(0)

    def test_panels_are_dark_by_default(self):
        self.b.build(example_copy(), self.out, layout="panels")
        self.assertNotIn("panels--light", self.body())
        self.assertIn('name="theme-color" content="#', self.index())
        self.assertNotIn('content="#ffffff"', self.index())

    def test_light_mode_is_a_choice(self):
        self.b.build(example_copy(), self.out, layout="panels", mode="light")
        self.assertIn('class="panels panels--light"', self.body())
        self.assertIn('name="theme-color" content="#ffffff"', self.index())

    def test_light_mode_needs_panels(self):
        with self.assertRaisesRegex(ValueError, "panels"):
            self.b.build(example_copy(), self.out, mode="light")

    def test_unknown_mode_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "mode"):
            self.b.build(example_copy(), self.out, layout="panels", mode="sepia")

    def test_panels_css_has_a_dark_default_and_a_light_mode(self):
        with open(os.path.join(TEMPLATE_DIR, "panels.css"), encoding="utf-8") as f:
            css = f.read()
        self.assertRegex(css, r"\.panels\s*\{[^}]*--bg:\s*#0", "a dark page by default")
        self.assertRegex(css, r"\.panels--light\s*\{[^}]*--bg:\s*#f", "a light page when asked")
        self.assertRegex(css, r"\.panels \.intro[^{]*\{[^}]*--text:", "the intro is a product panel with its own colours")
        self.assertRegex(css, r"\.panels \.walkthrough[^{]*\{[^}]*--text:")
        self.assertRegex(css, r"@media \(max-width: 760px\)", "panels stack on phones")
        self.assertNotRegex(css.split("@media")[0].split(".panels--light")[0], r"background:\s*#fff",
                            "no light surfaces hard-coded into the dark default")

    def panels_css(self):
        with open(os.path.join(TEMPLATE_DIR, "panels.css"), encoding="utf-8") as f:
            return f.read()

    def test_detail_grid_has_no_orphan_row_of_threes(self):
        self.assertRegex(self.panels_css(), r"\.detail-grid:has\(> :nth-child\(3n\):last-child\)\s*\{[^}]*repeat\(3,",
                         "six or nine details sit in threes, not four and an orphan two")

    def test_phone_keeps_the_fullbleed_shot_tall_enough_to_read(self):
        css = self.panels_css()
        phone = css[css.index("@media (max-width: 760px)"):]
        self.assertRegex(phone, r"\.fullbleed (img|video)[^{]*\{[^}]*object-fit:\s*cover", "crops instead of shrinking")

    def test_cli_flag(self):
        copy_path = os.path.join(self.dir.name, "copy.json")
        with open(copy_path, "w") as f:
            json.dump(example_copy(), f)
        r = run("python3", os.path.join(SCRIPTS, "build_page.py"), copy_path, "--out", self.out, "--layout", "panels")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("panels.css", r.stdout)
        r = run("python3", os.path.join(SCRIPTS, "build_page.py"), copy_path, "--out", self.out,
                "--layout", "panels", "--depth")
        self.assertEqual(r.returncode, 2)
        self.assertIn("panels", r.stderr)
        r = run("python3", os.path.join(SCRIPTS, "build_page.py"), copy_path, "--out", self.out,
                "--layout", "panels", "--mode", "light")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("light", r.stdout)


class ModeSwitchTest(unittest.TestCase):
    """Panels pages carry a dark/light switch in the nav. The built mode is the default; a
    visitor's choice is kept for their next visit and applied before the first paint."""

    def setUp(self):
        self.b = load("build_page")
        self.dir = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.dir.name, "landing")

    def tearDown(self):
        self.dir.cleanup()

    def index(self):
        with open(os.path.join(self.out, "index.html"), encoding="utf-8") as f:
            return f.read()

    def switch(self):
        m = re.search(r"<button[^>]*data-mode-switch[^>]*>", self.index())
        return m.group(0) if m else None

    def test_panels_page_has_a_switch_in_the_nav(self):
        self.b.build(example_copy(), self.out, layout="panels")
        page = self.index()
        nav = page[page.index('data-section="nav"'):page.index("</header>")]
        self.assertIn("data-mode-switch", nav)
        button = self.switch()
        self.assertIn('type="button"', button)
        self.assertIn('aria-label="Light mode"', button, "a toggle keeps one label; aria-pressed carries the state")
        self.assertIn('aria-pressed="false"', button, "dark by default")

    def test_light_build_starts_pressed(self):
        self.b.build(example_copy(), self.out, layout="panels", mode="light")
        self.assertIn('aria-pressed="true"', self.switch())

    def test_choice_is_applied_before_the_first_paint(self):
        self.b.build(example_copy(), self.out, layout="panels")
        page = self.index()
        body = re.search(r"<body[^>]*>", page).end()
        script = page.find("<script>", body)
        self.assertGreater(script, 0, "an inline script")
        self.assertLess(script, page.index('data-section="nav"'), "it runs before any section is drawn")
        self.assertIn("localStorage", page[script:])

    def test_stack_page_has_no_switch(self):
        self.b.build(example_copy(), self.out)
        self.assertIsNone(self.switch())
        self.assertNotIn("localStorage", self.index())

    def test_switch_can_be_left_out(self):
        self.b.build(example_copy(), self.out, layout="panels", switch=False)
        self.assertIsNone(self.switch())
        self.assertNotIn("localStorage", self.index())

    def test_switch_is_styled_in_both_modes(self):
        with open(os.path.join(TEMPLATE_DIR, "panels.css"), encoding="utf-8") as f:
            css = f.read()
        self.assertRegex(css, r"\.mode-switch\s*\{")
        self.assertRegex(css, r"\.panels--light \.mode-switch", "the icon changes with the mode")

    def test_cli_no_switch(self):
        copy_path = os.path.join(self.dir.name, "copy.json")
        with open(copy_path, "w") as f:
            json.dump(example_copy(), f)
        r = run("python3", os.path.join(SCRIPTS, "build_page.py"), copy_path, "--out", self.out,
                "--layout", "panels", "--no-switch")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIsNone(self.switch())

    @unittest.skipUnless(has_node() and has_playwright(), "needs node and playwright")
    def test_switch_flips_the_page_and_remembers(self):
        self.b.build(example_copy(), self.out, layout="panels")
        page = os.path.join(self.out, "index.html")
        js = (
            "const { chromium } = require('playwright');"
            "(async () => { const b = await chromium.launch(); const ctx = await b.newContext();"
            " const p = await ctx.newPage({ viewport: { width: 1200, height: 800 } });"
            " const errors = []; p.on('pageerror', e => errors.push(String(e)));"
            f" await p.goto('file://' + {json.dumps(page)});"
            " const look = () => p.evaluate(() => ({"
            "   light: document.body.classList.contains('panels--light'),"
            "   pressed: document.querySelector('[data-mode-switch]').getAttribute('aria-pressed'),"
            "   theme: document.querySelector('meta[name=theme-color]').content,"
            "   bg: getComputedStyle(document.body).backgroundColor }));"
            " const out = { start: await look() };"
            " await p.click('[data-mode-switch]'); out.flipped = await look();"
            " await p.reload(); out.reloaded = await look();"
            " await p.click('[data-mode-switch]'); out.back = await look();"
            " out.errors = errors; console.log(JSON.stringify(out)); await b.close(); })()"
            ".catch(e => { console.error(e); process.exit(1); });"
        )
        r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out["errors"], [])
        self.assertEqual((out["start"]["light"], out["start"]["pressed"]), (False, "false"))
        self.assertEqual((out["flipped"]["light"], out["flipped"]["pressed"]), (True, "true"))
        self.assertEqual(out["flipped"]["theme"], "#ffffff")
        self.assertEqual(out["flipped"]["bg"], "rgb(255, 255, 255)")
        self.assertTrue(out["reloaded"]["light"], "the choice is kept for the next visit")
        self.assertEqual(out["reloaded"]["pressed"], "true")
        self.assertEqual((out["back"]["light"], out["back"]["theme"]), (False, "#050506"))


class ArtDirectionFixesTest(unittest.TestCase):
    """What the default persona's review found on the demo: the switch competed with the
    primary button, light mode kept the dark wallpaper and a dark walkthrough slab, and the
    callout's code shrank past reading on phones."""

    def setUp(self):
        self.b = load("build_page")
        self.dir = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.dir.name, "landing")
        with open(os.path.join(TEMPLATE_DIR, "panels.css"), encoding="utf-8") as f:
            self.css = f.read()

    def tearDown(self):
        self.dir.cleanup()

    def index(self):
        with open(os.path.join(self.out, "index.html"), encoding="utf-8") as f:
            return f.read()

    def test_tiles_in_a_row_fill_their_frames(self):
        with open(os.path.join(TEMPLATE_DIR, "page.css"), encoding="utf-8") as f:
            page = f.read()
        self.assertRegex(page, r"\.media-row \.frame (img|video)[^{]*\{[^}]*height: 100%[^}]*object-fit: cover",
                         "tiles of different shapes share a row's height, with no strip under the shorter one")

    def test_switch_is_quiet_until_hovered(self):
        rule = re.search(r"\.mode-switch \{[^}]*\}", self.css).group(0)
        self.assertIn("background: transparent", rule, "it must not compete with the primary button")
        self.assertRegex(self.css, r"\.mode-switch:hover \{[^}]*var\(--pill")

    def light_copy(self):
        copy = example_copy()
        copy["hero"]["backdrop"]["light"] = "img/wallpaper-light.png"
        return copy

    def test_backdrop_can_have_a_light_version(self):
        self.b.build(self.light_copy(), self.out, layout="panels")
        page = self.index()
        hero = page[page.index('data-section="hero"'):page.index('data-section="intro"')]
        self.assertRegex(hero, r'<img class="pane__backdrop pane__backdrop--light"[^>]*src="img/wallpaper-light.png"[^>]*loading="lazy"')
        self.assertRegex(hero, r'<img class="pane__backdrop pane__backdrop--dark"[^>]*src="img/wallpaper.png"')
        self.assertRegex(self.css, r"\.pane__backdrop--light \{[^}]*display: none")
        self.assertRegex(self.css, r"\.panels--light \.pane__backdrop--dark \{[^}]*display: none")
        self.assertRegex(self.css, r"\.panels--light \.pane__backdrop--light \{[^}]*display: block")

    def test_backdrop_without_a_light_version_is_unchanged(self):
        self.b.build(example_copy(), self.out, layout="panels")
        self.assertNotIn("pane__backdrop--light", self.index())

    def test_light_backdrop_is_linted(self):
        copy = self.light_copy()
        for src in example_images(example_copy()):
            write_tree(self.out, {src: TINY_PNG})
        self.b.build(copy, self.out, layout="panels")
        problems = self.b.lint(copy, self.out)
        self.assertTrue(any("wallpaper-light.png" in p for p in problems), problems)
        write_tree(self.out, {"img/wallpaper-light.png": TINY_PNG})
        self.assertEqual([p for p in self.b.lint(copy, self.out) if "wallpaper" in p], [])

    def test_light_walkthrough_is_a_light_panel(self):
        self.assertRegex(self.css, r"\.panels--light \.walkthrough \{[^}]*--panel: #f",
                         "commands are copy, not product imagery: no dark slab on a light page")

    def test_phone_crops_the_callout_art_to_a_readable_size(self):
        phone = self.css[self.css.index("@media (max-width: 760px)"):]
        self.assertRegex(phone, r"\.panels \.callout__art \{[^}]*object-fit: cover")


def relay_copy():
    copy = example_copy()
    copy["intro"]["relay"] = True
    copy["intro"]["media"] = [
        {"src": "img/a.png", "alt": "A terminal", "video": "video/a.mp4", "step": "You type"},
        {"src": "img/b.png", "alt": "What it does", "video": "video/b.mp4", "step": "It runs"},
    ]
    return copy


class RelayTest(unittest.TestCase):
    """intro.relay: two loops take turns instead of moving side by side, with a bridge
    between them naming each step; the step playing is lit, the resting tile is dimmed."""

    def setUp(self):
        self.b = load("build_page")
        self.dir = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.dir.name, "landing")

    def tearDown(self):
        self.dir.cleanup()

    def intro(self, copy):
        self.b.build(copy, self.out, layout="panels")
        with open(os.path.join(self.out, "index.html"), encoding="utf-8") as f:
            page = f.read()
        return page[page.index('data-section="intro"'):page.index("</section>", page.index('data-section="intro"'))], page

    def test_relay_row_has_a_bridge_with_the_steps(self):
        intro, page = self.intro(relay_copy())
        self.assertIn('class="media-row media-row--relay" data-relay', intro)
        bridge = re.search(r'<ol class="relay"[^>]*>(.*?)</ol>', intro, re.S)
        self.assertIsNotNone(bridge, "a bridge between the tiles")
        self.assertEqual(re.findall(r"<li[^>]*data-step[^>]*>.*?<span class=\"relay__label\">(.*?)</span>", bridge.group(1)),
                         ["You type", "It runs"])
        self.assertLess(intro.index('src="video/a.mp4"'), intro.index('<ol class="relay"'))
        self.assertLess(intro.index('<ol class="relay"'), intro.index('src="video/b.mp4"'), "the bridge sits between the tiles")

    def test_relay_videos_wait_their_turn(self):
        intro, page = self.intro(relay_copy())
        for v in re.findall(r"<video[^>]*>", intro):
            self.assertNotIn(" loop", v, "each plays once per turn")
            self.assertNotIn(" autoplay", v, "the relay script starts them")
            self.assertIn("muted", v)
        self.assertIn("data-relay", page[page.index("<script", page.index('data-section="intro"')):])

    def test_without_relay_the_row_is_unchanged(self):
        intro, page = self.intro(example_copy())
        self.assertNotIn("data-relay", page)
        self.assertNotIn('class="relay"', intro)

    def test_relay_is_linted(self):
        copy = relay_copy()
        del copy["intro"]["media"][1]["step"]
        copy["intro"]["media"].append({"src": "img/c.png", "alt": "c"})
        self.b.build(copy, self.out, layout="panels")
        problems = [p for p in self.b.lint(copy, self.out) if "relay" in p]
        self.assertTrue(any("two" in p for p in problems), problems)
        copy = relay_copy()
        del copy["intro"]["media"][1]["step"]
        problems = [p for p in self.b.lint(copy, self.out) if "relay" in p]
        self.assertTrue(any("step" in p for p in problems), problems)

    def test_relay_is_styled(self):
        with open(os.path.join(TEMPLATE_DIR, "page.css"), encoding="utf-8") as f:
            css = f.read()
        self.assertRegex(css, r"\.media-row--relay \{[^}]*grid-template-columns: 1fr auto 1fr")
        self.assertRegex(css, r"\[data-active\]", "the step playing is lit")
        self.assertRegex(css, r"@media \(max-width: 760px\)[\s\S]*\.media-row--relay")

    @unittest.skipUnless(has_playwright() and shutil.which("ffmpeg"), "needs Playwright and ffmpeg")
    def test_one_tile_moves_at_a_time(self):
        copy = relay_copy()
        for src in example_images(example_copy()):
            write_tree(self.out, {src: TINY_PNG})
        write_tree(self.out, {"img/a.png": TINY_PNG, "img/b.png": TINY_PNG})
        os.makedirs(os.path.join(self.out, "video"), exist_ok=True)
        for name in ("a", "b"):
            r = run("ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=320x180:rate=10:duration=1",
                    "-pix_fmt", "yuv420p", "-c:v", "libvpx-vp9", os.path.join(self.out, "video", f"{name}.mp4"))
            self.assertEqual(r.returncode, 0, r.stderr)
        self.b.build(copy, self.out, layout="panels")
        page = os.path.join(self.out, "index.html")
        js = (
            "const { chromium } = require('playwright');"
            "(async () => { const b = await chromium.launch(); const out = {};"
            " for (const motion of ['no-preference', 'reduce']) {"
            "  const ctx = await b.newContext({ reducedMotion: motion, viewport: { width: 1200, height: 900 } });"
            "  const p = await ctx.newPage(); const errors = []; p.on('pageerror', e => errors.push(String(e)));"
            f"  await p.goto('file://' + {json.dumps(page)});"
            "  await p.evaluate(() => document.querySelector('[data-relay]').scrollIntoView());"
            "  const look = () => p.evaluate(() => ({"
            "    playing: [...document.querySelectorAll('[data-relay] video')].map(v => !v.paused),"
            "    tiles: [...document.querySelectorAll('[data-relay] .frame')].map(f => f.hasAttribute('data-active')),"
            "    steps: [...document.querySelectorAll('[data-step]')].map(s => s.hasAttribute('data-active')) }));"
            "  await p.waitForTimeout(400); const first = await look();"
            "  await p.waitForTimeout(1400); const second = await look();"
            "  out[motion] = { first, second, errors }; await ctx.close(); }"
            " console.log(JSON.stringify(out)); await b.close(); })()"
            ".catch(e => { console.error(e); process.exit(1); });"
        )
        r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        go = out["no-preference"]
        self.assertEqual(go["errors"], [])
        self.assertEqual(go["first"]["playing"], [True, False], "the first plays, the second waits")
        self.assertEqual(go["first"]["steps"], [True, False])
        self.assertEqual(go["first"]["tiles"], [True, False])
        self.assertEqual(go["second"]["playing"], [False, True], "then it hands over")
        self.assertEqual(go["second"]["steps"], [False, True])
        still = out["reduce"]
        self.assertEqual(still["second"]["playing"], [False, False], "reduced motion: nothing plays")
        self.assertEqual(still["second"]["tiles"], [False, False], "and nothing is dimmed")


PERSONA = os.path.join(SCRIPTS, "persona.py")
ART_DIRECTION = os.path.join(SKILL, "references", "art-direction.md")


class PersonaTest(unittest.TestCase):
    """--persona: who designs the page. The default is references/art-direction.md; a file or
    a role replaces it, and the house checks hold whoever it is."""

    def setUp(self):
        self.p = load("persona")
        self.dir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.dir.cleanup()

    def art_direction(self):
        with open(ART_DIRECTION, encoding="utf-8") as f:
            return f.read()

    def test_art_direction_defines_the_default_persona(self):
        text = self.art_direction()
        for heading in ("## Who you are", "## How you work", "## Non-negotiables",
                        "## Decision rules", "## Review checklist", "## House checks"):
            self.assertIn(heading, text)
        checks = self.p.section(text, "Review checklist")
        self.assertGreaterEqual(len(re.findall(r"(?m)^- ", checks)), 6, "a checklist to review against")

    def test_default_is_the_art_direction(self):
        brief = self.p.resolve(None)
        self.assertEqual(brief.source, ART_DIRECTION)
        self.assertEqual(brief.kind, "default")
        self.assertEqual(brief.text, self.art_direction())
        for name in ("default", "art-direction"):
            self.assertEqual(self.p.resolve(name).kind, "default")

    def test_a_persona_file_replaces_it_but_keeps_the_house_checks(self):
        path = os.path.join(self.dir.name, "brutalist.md")
        with open(path, "w") as f:
            f.write("# Brutalist\n\n## Review checklist\n\n- Raw grid, no rounded corners.\n")
        brief = self.p.resolve(path)
        self.assertEqual((brief.kind, brief.source), ("file", path))
        self.assertIn("Raw grid", brief.text)
        self.assertNotIn("## Who you are", brief.text, "the default persona is replaced, not mixed in")
        self.assertIn("## House checks", brief.text)
        self.assertEqual(brief.warnings, [])

    def test_a_file_without_a_checklist_is_warned_about(self):
        path = os.path.join(self.dir.name, "vague.md")
        with open(path, "w") as f:
            f.write("# Vague\n\nMake it nice.\n")
        brief = self.p.resolve(path)
        self.assertTrue(any("Review checklist" in w for w in brief.warnings))

    def test_a_missing_file_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "not found"):
            self.p.resolve(os.path.join(self.dir.name, "nope.md"))

    def test_a_role_becomes_a_brief_to_finish(self):
        brief = self.p.resolve("editorial magazine art director")
        self.assertEqual(brief.kind, "role")
        self.assertIn("editorial magazine art director", brief.text)
        self.assertIn("## Review checklist", brief.text, "the role writes its own checks before designing")
        self.assertIn("/prodigy", brief.text)
        self.assertIn("## House checks", brief.text)
        self.assertNotIn("## Who you are", brief.text)

    def test_cli_writes_the_brief(self):
        out = os.path.join(self.dir.name, "landing", "persona.md")
        r = run("python3", PERSONA, "--out", out)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("art-direction.md", r.stdout)
        with open(out, encoding="utf-8") as f:
            self.assertEqual(f.read(), self.art_direction())
        r = run("python3", PERSONA, "--persona=minimalist Swiss typographer", "--out", out)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("role", r.stdout)
        r = run("python3", PERSONA, "--persona", os.path.join(self.dir.name, "nope.md"), "--out", out)
        self.assertEqual(r.returncode, 2)
        self.assertIn("not found", r.stderr)

    def test_skill_documents_the_flow_mockup(self):
        with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as f:
            self.assertIn("flow.html", f.read())
        with open(os.path.join(SKILL, "references", "rendering.md"), encoding="utf-8") as f:
            self.assertIn("## Flow", f.read())

    def test_skill_documents_the_option(self):
        with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as f:
            skill = f.read()
        self.assertIn("`--persona`", skill)
        self.assertIn("references/art-direction.md", skill)
        self.assertIn("scripts/persona.py", skill)


class FullbleedVideoTest(unittest.TestCase):
    """A fullbleed image may carry a looping video (a macro shot), like an intro tile."""

    def setUp(self):
        self.b = load("build_page")
        self.dir = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.dir.name, "landing")

    def tearDown(self):
        self.dir.cleanup()

    def build(self, fullbleed, depth=False):
        copy = {
            "name": "Tidewatch",
            "hero": {"headline": "Logs without the noise", "primary": {"label": "Install", "href": "#install"}},
            "fullbleed": fullbleed,
        }
        self.b.build(copy, self.out, depth=depth)
        with open(os.path.join(self.out, "index.html"), encoding="utf-8") as f:
            return re.search(r'<section class="fullbleed.*?</section>', f.read(), re.S).group(0)

    def test_video_with_its_image_as_poster(self):
        section = self.build({"image": {"src": "img/macro.png", "alt": "The session list, seen up close",
                                        "video": "video/macro.mp4"}})
        self.assertIn('<video src="video/macro.mp4" poster="img/macro.png"', section)
        self.assertIn('aria-label="The session list, seen up close"', section)
        self.assertRegex(section, r"<video[^>]* autoplay muted loop playsinline")
        self.assertNotIn("<img", section)

    def test_image_alone_stays_an_image(self):
        section = self.build({"image": {"src": "img/wide.png", "alt": "Wide"}})
        self.assertIn('<img src="img/wide.png" alt="Wide"', section)
        self.assertNotIn("<video", section)


class TwoToneTest(unittest.TestCase):
    """headline_dim / title_dim: a second phrase set in the muted colour after the first."""

    def setUp(self):
        self.b = load("build_page")
        self.dir = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.dir.name, "landing")

    def tearDown(self):
        self.dir.cleanup()

    def copy(self, **hero):
        return {
            "name": "Tidewatch",
            "hero": {"headline": "Meet Tidewatch.", "primary": {"label": "Install", "href": "#install"}, **hero},
        }

    def index(self, copy):
        self.b.build(copy, self.out)
        with open(os.path.join(self.out, "index.html"), encoding="utf-8") as f:
            return f.read()

    def test_hero_headline_with_a_dim_continuation(self):
        html = self.index(self.copy(headline_dim="Logs <minus> the noise."))
        self.assertIn('<h1 class="hero__title">Meet Tidewatch. <span class="dim">Logs &lt;minus&gt; the noise.</span></h1>', html)

    def test_no_dim_part_no_span(self):
        self.assertIn('<h1 class="hero__title">Meet Tidewatch.</h1>', self.index(self.copy()))

    def test_section_titles_take_a_dim_part(self):
        copy = self.copy()
        copy["intro"] = {"title": "Watch folders.", "title_dim": "Not files.", "body": "x"}
        copy["features"] = {"title": "Two commands.", "title_dim": "Most of the work.", "items": []}
        html = self.index(copy)
        self.assertIn('<h2>Watch folders. <span class="dim">Not files.</span></h2>', html)
        self.assertIn('<h2>Two commands. <span class="dim">Most of the work.</span></h2>', html)

    def test_dim_style_uses_the_muted_colour(self):
        with open(os.path.join(TEMPLATE_DIR, "page.css"), encoding="utf-8") as f:
            self.assertRegex(f.read(), r"\.dim\s*\{[^}]*color:\s*var\(--muted\)")

    def test_lint_counts_both_parts_of_the_headline(self):
        os.makedirs(self.out, exist_ok=True)
        ok = self.b.lint(self.copy(headline_dim="Logs minus the noise."), self.out)
        self.assertFalse([p for p in ok if "headline" in p])
        long = self.b.lint(self.copy(headline_dim="Every log line that matters, nothing else."), self.out)
        self.assertTrue([p for p in long if p.startswith("hero.headline")], long)


RENDER = os.path.join(SCRIPTS, "render.js")
REVIEW = os.path.join(SCRIPTS, "review.js")


@unittest.skipUnless(has_node(), "needs Node")
class NodeScriptsTest(unittest.TestCase):
    def test_scripts_parse(self):
        for script in (RENDER, REVIEW, COMPARE, os.path.join(TEMPLATE_DIR, "depth.js")):
            r = run("node", "--check", script)
            self.assertEqual(r.returncode, 0, r.stderr)

    def choose(self, **opts):
        code = f"console.log(JSON.stringify(require({json.dumps(RENDER)}).chooseRenderer({json.dumps(opts)})))"
        r = run("node", "-e", code)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_playwright_is_the_default(self):
        self.assertEqual(self.choose(gpu=True)["renderer"], "playwright")
        self.assertEqual(self.choose(gpu=False)["renderer"], "playwright")

    def test_sandom_only_when_requested_and_a_gpu_is_found(self):
        self.assertEqual(self.choose(requested="sandom", gpu=True)["renderer"], "sandom")
        fallback = self.choose(requested="sandom", gpu=False)
        self.assertEqual(fallback["renderer"], "playwright")
        self.assertIn("GPU", fallback["note"])

    def test_unknown_renderer_is_an_error(self):
        code = f"require({json.dumps(RENDER)}).chooseRenderer({{requested: 'canvas'}})"
        self.assertNotEqual(run("node", "-e", code).returncode, 0)


@unittest.skipUnless(has_playwright(), "needs Node and Playwright")
class RenderTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.d = self.dir.name

    def tearDown(self):
        self.dir.cleanup()

    def page(self, name, body, meta=""):
        path = os.path.join(self.d, name)
        with open(path, "w") as f:
            f.write(f"<!doctype html><html><head>{meta}</head><body style='margin:0;background:#123'>{body}</body></html>")
        return path

    def test_renders_png_at_size_and_scale(self):
        src = self.page("a.html", "<h1 style='color:#fff'>Hello</h1>")
        out = os.path.join(self.d, "a.png")
        r = run("node", RENDER, src, "--out", out, "--width", "400", "--height", "300", "--scale", "2")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(png_size(out), (800, 600))
        log = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(log["renderer"], "playwright")

    def test_size_from_meta_tag(self):
        src = self.page("b.html", "<p>x</p>", '<meta name="rexify:size" content="320x200">')
        r = run("node", RENDER, src, "--out-dir", self.d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(png_size(os.path.join(self.d, "b.png")), (320, 200))

    def test_sandom_without_gpu_falls_back_and_logs_it(self):
        src = self.page("c.html", "<p>x</p>")
        logfile = os.path.join(self.d, "render-log.jsonl")
        r = run("node", RENDER, src, "--out-dir", self.d, "--width", "200", "--height", "100",
                "--renderer", "sandom", "--log", logfile)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.exists(os.path.join(self.d, "c.png")))
        with open(logfile) as f:
            entry = json.loads(f.read().strip().splitlines()[-1])
        self.assertEqual(entry["renderer"], "playwright")
        self.assertTrue(entry["note"])

    def test_every_mockup_renders(self):
        mockups = sorted(f for f in os.listdir(MOCKUPS_DIR) if f.endswith(".html"))
        self.assertGreaterEqual(len(mockups), 7)
        r = run("node", RENDER, *[os.path.join(MOCKUPS_DIR, m) for m in mockups], "--out-dir", self.d)
        self.assertEqual(r.returncode, 0, r.stderr)
        for m in mockups:
            out = os.path.join(self.d, m[:-5] + ".png")
            w, h = png_size(out)
            self.assertGreaterEqual(w, 300, m)
            self.assertGreater(os.path.getsize(out), 4000, f"{m} looks blank")


@unittest.skipUnless(has_playwright(), "needs Node and Playwright")
class CutoutTest(unittest.TestCase):
    """--cutout renders one element on a transparent background, for 3D layering."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.d = self.dir.name

    def tearDown(self):
        self.dir.cleanup()

    def test_element_alone_with_transparent_corners(self):
        page = os.path.join(self.d, "card.html")
        with open(page, "w") as f:
            f.write("<!doctype html><body style='margin:0;background:#123;display:grid;place-items:center;height:100vh'>"
                    "<div class=card style='width:200px;height:100px;border-radius:30px;background:#6ee7b7;"
                    "box-shadow:0 30px 60px #000, inset 0 1px 0 #fff'></div></body>")
        out = os.path.join(self.d, "card.png")
        r = run("node", RENDER, page, "--out", out, "--width", "400", "--height", "300",
                "--scale", "2", "--cutout", ".card")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(png_size(out), (400, 200))
        self.assertEqual(png_first_pixel(out)[3], 0, "the rounded corner is see-through, with no shadow")
        self.assertEqual(json.loads(r.stdout.strip().splitlines()[-1])["cutout"], ".card")

    def test_missing_element_is_an_error(self):
        page = os.path.join(self.d, "empty.html")
        with open(page, "w") as f:
            f.write("<!doctype html><body>nothing</body>")
        r = run("node", RENDER, page, "--out-dir", self.d, "--cutout", ".term")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn(".term", r.stderr)

    def test_at_sets_the_virtual_clock_for_a_still(self):
        page = os.path.join(self.d, "clock.html")
        with open(page, "w") as f:
            f.write("<!doctype html><body style='margin:0'><script>window.setT=t=>{document.body.style.background="
                    "t>1?'rgb(255,0,0)':'rgb(0,0,255)'};setT(0)</script></body>")
        out = os.path.join(self.d, "clock.png")
        r = run("node", RENDER, page, "--out", out, "--width", "20", "--height", "20", "--at", "2")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(png_first_pixel(out)[:3], (255, 0, 0))

    def test_terminal_mockup_cuts_out(self):
        r = run("node", RENDER, os.path.join(MOCKUPS_DIR, "terminal.html"), "--out-dir", self.d,
                "--cutout", ".term", "--at", "6")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(png_first_pixel(os.path.join(self.d, "terminal.png"))[3], 0)


def solid_png(path, w, h, rgb, box=None, box_rgb=(255, 255, 255)):
    """Write a w x h PNG of one colour, with an optional (x0, y0, x1, y1) box of another."""
    import zlib
    rows = []
    for y in range(h):
        row = bytearray([0])
        for x in range(w):
            inside = box and box[0] <= x < box[2] and box[1] <= y < box[3]
            row += bytes(box_rgb if inside else rgb)
        rows.append(bytes(row))

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    data += chunk(b"IDAT", zlib.compress(b"".join(rows))) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(data)


COMPARE = os.path.join(SCRIPTS, "compare.js")


@unittest.skipUnless(has_playwright(), "needs Node and Playwright")
class CompareTest(unittest.TestCase):
    """The twin check: how far a mockup is from a real screenshot."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.d = self.dir.name
        self.ref = os.path.join(self.d, "ref.png")
        solid_png(self.ref, 100, 80, (16, 18, 15))

    def tearDown(self):
        self.dir.cleanup()

    def compare(self, candidate, *extra):
        r = run("node", COMPARE, self.ref, candidate, *extra)
        return r, json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else None

    def test_identical_images_match(self):
        same = os.path.join(self.d, "same.png")
        solid_png(same, 100, 80, (16, 18, 15))
        r, result = self.compare(same)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(result["mismatch"], 0)

    def test_difference_is_measured_and_drawn(self):
        other = os.path.join(self.d, "other.png")
        solid_png(other, 100, 80, (16, 18, 15), box=(0, 0, 50, 40))  # a quarter differs
        diff = os.path.join(self.d, "diff.png")
        r, result = self.compare(other, "--threshold", "0.1", "--diff", diff)
        self.assertEqual(r.returncode, 1, "a quarter off is over a 10% threshold")
        self.assertAlmostEqual(result["mismatch"], 0.25, places=2)
        self.assertEqual(png_size(diff), (100, 80))
        r, _ = self.compare(other, "--threshold", "0.3")
        self.assertEqual(r.returncode, 0)

    def test_html_twin_is_rendered_at_the_reference_size(self):
        twin = os.path.join(self.d, "twin.html")
        with open(twin, "w") as f:
            f.write("<!doctype html><body style='margin:0;background:rgb(16,18,15)'></body>")
        r, result = self.compare(twin)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLess(result["mismatch"], 0.01)

    def test_size_mismatch_is_an_error(self):
        small = os.path.join(self.d, "small.png")
        solid_png(small, 50, 40, (16, 18, 15))
        r, _ = self.compare(small)
        self.assertEqual(r.returncode, 2)
        self.assertIn("size", r.stderr)


HAS_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


@unittest.skipUnless(has_playwright() and HAS_FFMPEG, "needs Node, Playwright and ffmpeg")
class LoopTest(unittest.TestCase):
    """Loops come from a virtual clock: window.setT(t) per frame, then ffmpeg."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.d = self.dir.name

    def tearDown(self):
        self.dir.cleanup()

    def frames(self, video):
        r = run("ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
                "-show_entries", "stream=nb_read_frames,width,height", "-of", "json", video)
        return json.loads(r.stdout)["streams"][0]

    def test_loop_from_set_t(self):
        page = os.path.join(self.d, "spin.html")
        with open(page, "w") as f:
            f.write("<!doctype html><body style='margin:0;background:#000'><div id=b style='width:40px;height:40px;"
                    "background:#6ee7b7;position:absolute'></div><script>window.setT=t=>{b.style.left=(t*100)+'px'}"
                    "</script></body>")
        r = run("node", RENDER, page, "--loop", "--duration", "1", "--fps", "12",
                "--width", "320", "--height", "180", "--out-dir", self.d)
        self.assertEqual(r.returncode, 0, r.stderr)
        info = self.frames(os.path.join(self.d, "spin.mp4"))
        self.assertEqual(int(info["nb_read_frames"]), 12)
        self.assertEqual((info["width"], info["height"]), (320, 180))
        self.assertEqual(png_size(os.path.join(self.d, "spin.poster.png")), (320, 180))

    def test_loop_needs_set_t(self):
        page = os.path.join(self.d, "still.html")
        with open(page, "w") as f:
            f.write("<!doctype html><body>still</body>")
        r = run("node", RENDER, page, "--loop", "--duration", "1", "--out-dir", self.d)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("setT", r.stderr)

    def test_terminal_mockup_loops(self):
        r = run("node", RENDER, os.path.join(MOCKUPS_DIR, "terminal.html"), "--loop", "--duration", "0.5",
                "--fps", "12", "--out-dir", self.d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(int(self.frames(os.path.join(self.d, "terminal.mp4"))["nb_read_frames"]), 6)


@unittest.skipUnless(has_playwright(), "needs Node and Playwright")
class MacroRenderTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.d = self.dir.name
        self.page = os.path.join(MOCKUPS_DIR, "macro.html")

    def tearDown(self):
        self.dir.cleanup()

    def still(self, t):
        out = os.path.join(self.d, f"macro-{t}.png")
        r = run("node", RENDER, self.page, "--out", out, "--width", "400", "--height", "200", "--at", str(t))
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(out, "rb") as f:
            return f.read()

    def test_loop_is_seamless_and_moves(self):
        seconds = re.search(r"window\.LOOP_SECONDS\s*=\s*([\d.]+)", open(self.page).read()).group(1)
        start, end, middle = self.still(0), self.still(seconds), self.still(float(seconds) / 3)
        self.assertEqual(start, end, "the last frame of a loop matches the first")
        self.assertNotEqual(start, middle, "the story moves within the loop")


@unittest.skipUnless(has_playwright(), "needs Node and Playwright")
class ReviewTest(unittest.TestCase):
    def setUp(self):
        self.b = load("build_page")
        self.dir = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.dir.name, "landing")

    def tearDown(self):
        self.dir.cleanup()

    def review(self):
        shots = os.path.join(self.dir.name, "review")
        r = run("node", REVIEW, os.path.join(self.out, "index.html"), "--out-dir", shots)
        with open(os.path.join(shots, "review.json")) as f:
            return r, json.load(f), shots

    def test_example_page_passes_at_three_widths(self):
        copy = example_copy()
        for src in example_images(copy):
            write_tree(self.out, {src: TINY_PNG})
        self.b.build(copy, self.out)
        r, report, shots = self.review()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(report["ok"], report)
        self.assertEqual([w["width"] for w in report["widths"]], [1440, 1024, 390])
        for w in report["widths"]:
            self.assertTrue(os.path.exists(os.path.join(shots, w["screenshot"])))

    def test_depth_page_passes_without_script_errors(self):
        copy = example_copy()
        for src in example_images(copy):
            write_tree(self.out, {src: TINY_PNG})
        self.b.build(copy, self.out, depth=True)
        r, report, _ = self.review()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for w in report["widths"]:
            self.assertEqual(w["scriptErrors"], [])

    def test_panels_page_passes_at_three_widths(self):
        copy = example_copy()
        for src in example_images(copy):
            write_tree(self.out, {src: TINY_PNG})
        for mode in ("dark", "light"):
            self.b.build(copy, self.out, layout="panels", mode=mode)
            r, report, _ = self.review()
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertTrue(report["ok"], (mode, report))

    def test_script_error_is_reported(self):
        copy = example_copy()
        for src in example_images(copy):
            write_tree(self.out, {src: TINY_PNG})
        self.b.build(copy, self.out, depth=True)
        with open(os.path.join(self.out, "depth.js"), "w") as f:
            f.write("throw new Error('boom');")
        r, report, _ = self.review()
        self.assertEqual(r.returncode, 1)
        self.assertIn("boom", report["widths"][0]["scriptErrors"][0])

    def test_broken_image_is_reported(self):
        copy = example_copy()
        self.b.build(copy, self.out)  # no images written
        r, report, _ = self.review()
        self.assertEqual(r.returncode, 1)
        self.assertFalse(report["ok"])
        self.assertTrue(report["widths"][0]["brokenImages"])


class MockupFilesTest(unittest.TestCase):
    """Checks on the mockups that need no browser."""

    NAMES = ["window", "terminal", "phone", "code-card", "glass-cards", "icon-capsule", "wallpaper", "macro",
             "icon-tile", "flow"]

    def read(self, name):
        with open(os.path.join(MOCKUPS_DIR, f"{name}.html"), encoding="utf-8") as f:
            return f.read()

    def test_the_ten_mockups_exist(self):
        for name in self.NAMES:
            self.assertTrue(os.path.exists(os.path.join(MOCKUPS_DIR, f"{name}.html")), name)

    def test_each_mockup_declares_its_render_size(self):
        for name in self.NAMES:
            self.assertRegex(self.read(name), r'<meta name="rexify:size" content="\d+x\d+">', name)

    def test_each_mockup_marks_what_to_replace(self):
        for name in self.NAMES:
            self.assertIn("data-fill=", self.read(name), name)

    def test_terminal_runs_on_a_virtual_clock(self):
        text = self.read("terminal")
        self.assertIn("window.setT", text)
        self.assertNotRegex(text, r"setInterval|requestAnimationFrame|@keyframes", "no real-time animation")


class MacroMockupTest(unittest.TestCase):
    """macro.html: a UI laid flat, seen at an angle, sharp in a focus band and soft beyond it."""

    def setUp(self):
        with open(os.path.join(MOCKUPS_DIR, "macro.html"), encoding="utf-8") as f:
            self.text = f.read()

    def test_runs_on_a_virtual_clock(self):
        self.assertIn("window.setT", self.text)
        self.assertRegex(self.text, r"window\.LOOP_SECONDS\s*=", "says how long one seamless loop is")
        self.assertNotRegex(self.text, r"setInterval|setTimeout|requestAnimationFrame|@keyframes",
                            "no real-time animation")

    def test_has_a_soft_copy_and_a_sharp_focus_band(self):
        self.assertRegex(self.text, r"filter:\s*blur\(", "a blurred copy of the plane")
        self.assertIn("mask-image", self.text, "the sharp copy is masked to a focus band")
        self.assertRegex(self.text, r"perspective:\s*\d+px")
        self.assertRegex(self.text, r"rotateX\(")

    def test_content_is_written_once(self):
        self.assertEqual(self.text.count('data-fill="plane"'), 1, "one source of content, cloned into both copies")


FLOW = os.path.join(MOCKUPS_DIR, "flow.html")


class FlowMockupTest(unittest.TestCase):
    """flow.html: one command told as a story. It types itself, its parts are bracketed, the
    package saves to one folder, the matched items fill it, and the targets register."""

    def setUp(self):
        with open(FLOW, encoding="utf-8") as f:
            self.text = f.read()

    def test_runs_on_a_virtual_clock(self):
        self.assertIn("window.setT", self.text)
        self.assertRegex(self.text, r"window\.LOOP_SECONDS\s*=")
        self.assertNotRegex(self.text, r"setInterval|setTimeout|requestAnimationFrame|@keyframes",
                            "no real-time animation")

    def test_marks_the_command_parts_and_what_to_fill(self):
        for part in ("package", "pick", "targets"):
            self.assertIn(f'data-part="{part}"', self.text, part)
        for fill in ("command", "package", "folder", "items", "targets"):
            self.assertIn(f'data-fill="{fill}"', self.text, fill)


FLOW_PROBE = """
const L = window.LOOP_SECONDS, root = document.getElementById('flow');
const shown = (el) => +getComputedStyle(el).opacity > 0.5 && getComputedStyle(el).visibility !== 'hidden';
const snap = () => root.innerHTML + '|' + [...root.querySelectorAll('*')].map(e => e.getAttribute('style') || '').join(';');
const state = (t) => { window.setT(t);
  const items = [...document.querySelectorAll('[data-fill="items"] > *')];
  const targets = [...document.querySelectorAll('[data-fill="targets"] > *')];
  return { t, typed: document.querySelector('[data-typed]').textContent,
    items: items.filter(shown).length, total: items.length,
    registered: targets.filter(e => e.dataset.state === 'registered').length, targets: targets.length,
    pkg: shown(document.querySelector('[data-fill="package"]')) }; };
const out = []; for (let i = 0; i <= 96; i++) out.push(state(+(L * i / 96).toFixed(3)));
window.setT(L * 0.7); const hold = [...document.querySelectorAll('.node')].map(e => { const r = e.getBoundingClientRect();
  return { l: r.left, t: r.top, r: r.right, b: r.bottom }; });
window.setT(0); const a0 = snap(); window.setT(L); const aL = snap();
window.setT(L * 0.45); const m1 = snap(); window.setT(L * 0.2); window.setT(L * 0.45); const m2 = snap();
document.querySelector('[data-fill="targets"] > * b').textContent = 'A much longer target name';
document.querySelector('[data-fill="items"] > *').textContent = 'scrolls-explainer';
document.querySelector('.folder .path').textContent = '~/.config/sugatoray/aiskills/skills/';
window.setT(L * 0.7);
const wrapped = document.querySelector('.folder .path').getClientRects().length > 1
  || document.querySelector('.folder .path').getBoundingClientRect().height > 40;
const overflow = [...document.querySelectorAll('.node, .node *')].filter(e => !e.matches('.target b') && e.scrollWidth > e.clientWidth + 1)
  .map(e => e.className + ': ' + e.textContent.trim().slice(0, 40));
const capBoxes = [...document.querySelectorAll('.cap')].map(e => e.getBoundingClientRect());
const capHits = capBoxes.filter(c => [...document.querySelectorAll('.node')].some(n => { const r = n.getBoundingClientRect();
  return c.left < r.right && r.left < c.right && c.top < r.bottom && r.top < c.bottom; })).length;
const gaps = [...document.querySelectorAll('.node')].map(n => { const last = [...n.querySelectorAll('*')].reduce((m, e) =>
  Math.max(m, e.getBoundingClientRect().bottom), 0); return n.getBoundingClientRect().bottom - last; });
const fan = [...document.querySelectorAll('#reg path')].map((p, i) => ({ x0: +p.getAttribute('d').match(/L([\d.]+)/)[1],
  left: document.querySelectorAll('[data-fill="targets"] > *')[i].getBoundingClientRect().left - root.getBoundingClientRect().left }));
return { L, out, hold, fan, overflow, wrapped, capHits, gaps, seamless: a0 === aL, pure: m1 === m2,
  full: document.querySelector('[data-fill="command"]').dataset.command,
  vw: innerWidth, vh: innerHeight };
"""


@unittest.skipUnless(has_playwright(), "needs Node and Playwright")
class FlowStoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = probe_page(FLOW, FLOW_PROBE, 1600, 900)

    def test_ends_where_it_began_and_is_pure(self):
        self.assertTrue(self.r["seamless"], "the frame at LOOP_SECONDS is the frame at 0")
        self.assertTrue(self.r["pure"], "same t, same frame, whatever came before")

    def test_the_command_types_itself(self):
        out = self.r["out"]
        self.assertEqual(out[0]["typed"], "", "starts at an empty prompt")
        self.assertTrue(any(0 < len(s["typed"]) < len(self.r["full"]) for s in out), "typed letter by letter")
        self.assertTrue(any(s["typed"] == self.r["full"] for s in out), "the whole command")

    def test_items_fill_the_folder_one_by_one_after_the_package(self):
        out = self.r["out"]
        total = out[0]["total"]
        self.assertGreaterEqual(total, 3)
        counts = [s["items"] for s in out]
        self.assertIn(total, counts, "every item arrives")
        first_item = next(i for i, c in enumerate(counts) if c > 0)
        first_pkg = next(i for i, s in enumerate(out) if s["pkg"])
        self.assertLess(first_pkg, first_item, "the package saves before the folder fills")
        peak = counts.index(total)
        self.assertEqual(counts[first_item:peak + 1], sorted(counts[first_item:peak + 1]), "never goes backwards")
        self.assertGreaterEqual(len(set(counts[first_item:peak + 1])), 3, "arrives in steps, not all at once")

    def test_targets_register_after_the_folder_is_full(self):
        out = self.r["out"]
        total, n = out[0]["total"], out[0]["targets"]
        self.assertGreaterEqual(n, 2)
        full = next(i for i, s in enumerate(out) if s["items"] == total)
        first_reg = next(i for i, s in enumerate(out) if s["registered"] > 0)
        self.assertGreater(first_reg, full)
        self.assertIn(n, [s["registered"] for s in out], "every target registers")
        self.assertLess(max(i for i, s in enumerate(out) if s["registered"] == n), len(out) - 1,
                        "and clears before the loop ends")

    def test_long_names_stay_inside_their_cards(self):
        self.assertEqual(self.r["overflow"], [])

    def test_a_long_folder_path_stays_on_one_line(self):
        self.assertFalse(self.r["wrapped"])

    def test_labels_sit_clear_of_the_cards(self):
        self.assertEqual(self.r["capHits"], 0)

    def test_lines_have_room_to_fan_out(self):
        for f in self.r["fan"]:
            self.assertGreaterEqual(f["left"] - f["x0"], 50, f)

    def test_cards_fit_their_content(self):
        self.assertLessEqual(max(self.r["gaps"]), 60, "no empty space at the foot of a card")

    def test_nodes_fit_and_do_not_overlap_while_held(self):
        boxes = self.r["hold"]
        self.assertGreaterEqual(len(boxes), 3)
        for b in boxes:
            self.assertTrue(b["l"] >= 0 and b["t"] >= 0 and b["r"] <= self.r["vw"] and b["b"] <= self.r["vh"], b)
        for i, a in enumerate(boxes):
            for b in boxes[i + 1:]:
                self.assertFalse(a["l"] < b["r"] and b["l"] < a["r"] and a["t"] < b["b"] and b["t"] < a["b"], (a, b))


@unittest.skipUnless(has_playwright(), "needs Node and Playwright")
class FlowRenderTest(unittest.TestCase):
    def test_renders_a_seamless_still_pair(self):
        with tempfile.TemporaryDirectory() as d:
            seconds = re.search(r"window\.LOOP_SECONDS\s*=\s*([\d.]+)", open(FLOW).read()).group(1)
            stills = []
            for t in (0, seconds, float(seconds) * 0.7):
                out = os.path.join(d, f"f{t}.png")
                r = run("node", RENDER, FLOW, "--out", out, "--width", "400", "--height", "225", "--at", str(t))
                self.assertEqual(r.returncode, 0, r.stderr)
                stills.append(open(out, "rb").read())
            self.assertEqual(stills[0], stills[1])
            self.assertNotEqual(stills[0], stills[2])


def probe_page(page, script, width=1600, height=700):
    """Load a mockup in headless Chromium and return what `script` (a JS function body that
    returns JSON-able data) gives back."""
    js = (
        "const { chromium } = require('playwright');"
        "(async () => { const b = await chromium.launch();"
        f" const p = await b.newPage({{ viewport: {{ width: {width}, height: {height} }} }});"
        f" await p.goto('file://' + {json.dumps(page)});"
        f" const r = await p.evaluate(() => {{ {script} }});"
        " console.log(JSON.stringify(r)); await b.close(); })()"
        ".catch(e => { console.error(e); process.exit(1); });"
    )
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


STORY_PROBE = """
const L = window.LOOP_SECONDS, out = [];
const times = [];
for (let i = 0; i < 48; i++) times.push(+(L * i / 48).toFixed(3));
for (const t of times) {
  window.setT(t);
  const rows = (id) => [...document.querySelectorAll('#' + id + ' [data-at]')].map(r => ({
    top: Math.round(r.getBoundingClientRect().top * 10) / 10,
    tf: r.style.transform,
    status: (r.querySelector('[data-status]') || r).textContent.trim(),
    op: +getComputedStyle(r).opacity }));
  out.push({ t, cam: getComputedStyle(document.getElementById('cam')).transform,
    band: getComputedStyle(document.getElementById('sharp')).maskImage
       || getComputedStyle(document.getElementById('sharp')).webkitMaskImage,
    sharp: rows('sharp'), soft: rows('soft') });
}
const events = [];
for (const r of document.querySelectorAll('#sharp [data-at]'))
  for (const part of r.dataset.at.split(';')) events.push(parseFloat(part));
return { L, out, events };
"""


@unittest.skipUnless(has_playwright(), "needs Node and Playwright")
class MacroStoryTest(unittest.TestCase):
    """The macro shot is a locked camera on a live product: the story moves, the camera does not."""

    @classmethod
    def setUpClass(cls):
        cls.data = probe_page(os.path.join(MOCKUPS_DIR, "macro.html"), STORY_PROBE)

    def test_camera_is_locked(self):
        cams = {f["cam"] for f in self.data["out"]}
        self.assertEqual(len(cams), 1, "the camera holds still; the product moves, not the frame")

    def test_focus_band_is_fixed(self):
        bands = {f["band"] for f in self.data["out"]}
        self.assertEqual(len(bands), 1, "the focus stays on one band of the plane")

    def test_rows_move_between_groups(self):
        first = self.data["out"][0]["sharp"]
        self.assertGreaterEqual(len(first), 4, "a story needs a few rows")
        moved = [i for i in range(len(first))
                 if len({f["sharp"][i]["top"] for f in self.data["out"]}) > 1]
        self.assertGreaterEqual(len(moved), 2, "rows change place as their state changes")

    def test_statuses_change(self):
        first = self.data["out"][0]["sharp"]
        changed = [i for i in range(len(first))
                   if len({f["sharp"][i]["status"] for f in self.data["out"]}) > 1]
        self.assertGreaterEqual(len(changed), 2, "rows say what they are doing as it changes")

    def test_soft_and_sharp_copies_stay_in_step(self):
        for f in self.data["out"]:
            self.assertEqual([r["tf"] for r in f["sharp"]], [r["tf"] for r in f["soft"]], f["t"])

    def test_each_row_sits_under_its_own_heading_once_settled(self):
        page = os.path.join(MOCKUPS_DIR, "macro.html")
        L = self.data["L"]
        settled = sorted({round((e + 0.9) % L, 3) for e in self.data["events"]})
        script = """
const out = [];
for (const t of %s) {
  window.setT(t);
  const y = (el) => new DOMMatrix(getComputedStyle(el).transform).m42;
  const heads = [...document.querySelectorAll('#sharp [data-group]')].filter(h => +h.style.opacity > 0.5)
    .map(h => [h.dataset.group, y(h)]).sort((a, b) => a[1] - b[1]);
  for (const r of document.querySelectorAll('#sharp [data-at]')) {
    const above = heads.filter(h => h[1] < y(r)).pop();
    out.push([t, r.querySelector('b').textContent, r.dataset.state, above ? above[0] : null]);
  }
}
return out;""" % json.dumps(settled)
        for t, name, state, heading in probe_page(page, script):
            self.assertEqual(state, heading, f"{name} at t={t}")

    def test_rows_never_overlap_at_rest(self):
        # just before each event every row has settled; measured on the plane, not the screen
        L = self.data["L"]
        page = os.path.join(MOCKUPS_DIR, "macro.html")
        rests = sorted({round((e - 0.05) % L, 3) for e in self.data["events"]})
        script = "const out = [];" + "".join(
            f"window.setT({t}); out.push([...document.querySelectorAll('#sharp [data-at]')]"
            ".filter(r => +getComputedStyle(r).opacity > 0.5)"
            ".map(r => { const y = new DOMMatrix(getComputedStyle(r).transform).m42; return [y, y + r.offsetHeight]; }));"
            for t in rests) + "return out;"
        for t, boxes in zip(rests, probe_page(page, script)):
            boxes.sort()
            for (a0, a1), (b0, b1) in zip(boxes, boxes[1:]):
                self.assertLessEqual(a1, b0 + 1, f"rows overlap at t={t}")


class IconTileTest(unittest.TestCase):
    """icon-tile.html: the app icon as a thick, glossy tile seen from above at an angle."""

    def setUp(self):
        with open(os.path.join(MOCKUPS_DIR, "icon-tile.html"), encoding="utf-8") as f:
            self.text = f.read()

    def test_is_seen_at_an_angle(self):
        self.assertRegex(self.text, r"perspective:\s*\d+px")
        self.assertRegex(self.text, r"rotateX\(")
        self.assertRegex(self.text, r"rotateZ\(")

    def test_face_is_glossy_and_takes_the_accent(self):
        self.assertIn("radial-gradient", self.text, "a gloss highlight on the face")
        self.assertRegex(self.text, r"inset 0 [^;]*rgba\(255,\s*255,\s*255", "a rim of light around the face")
        self.assertIn("var(--accent)", self.text, "the face follows the theme accent")

    def test_glyph_is_replaceable(self):
        self.assertIn('data-fill="glyph"', self.text)


@unittest.skipUnless(has_playwright(), "needs Node and Playwright")
class IconTileRenderTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.d = self.dir.name
        self.page = os.path.join(MOCKUPS_DIR, "icon-tile.html")

    def tearDown(self):
        self.dir.cleanup()

    def test_tile_has_real_thickness(self):
        walls = probe_page(self.page, "return document.querySelectorAll('.icon-tile .wall').length;", 1024, 1024)
        self.assertGreaterEqual(walls, 16, "the side is built from stacked layers, so it has depth from any angle")

    def test_cuts_out_with_its_shadow_on_a_clear_background(self):
        r = run("node", RENDER, self.page, "--out-dir", self.d, "--cutout", ".icon-tile")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(png_first_pixel(os.path.join(self.d, "icon-tile.png"))[3], 0)


class IconCapsuleGlossTest(unittest.TestCase):
    def test_capsule_face_is_glossy(self):
        with open(os.path.join(MOCKUPS_DIR, "icon-capsule.html"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("radial-gradient", text.split("<body>")[0].split(".icon {")[1], "a gloss highlight on the icon")
        self.assertIn("var(--accent)", text.split(".icon {")[1].split("}")[0], "the face follows the theme accent")


class SkillLayoutTest(unittest.TestCase):
    def read(self, *parts):
        with open(os.path.join(SKILL, *parts), encoding="utf-8") as f:
            return f.read()

    def frontmatter(self):
        text = self.read("SKILL.md")
        m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        self.assertIsNotNone(m, "SKILL.md starts with frontmatter")
        return m.group(1), text

    def test_frontmatter(self):
        fm, _ = self.frontmatter()
        self.assertRegex(fm, r"(?m)^name: rexify$")
        desc = re.search(r'(?m)^description: "(.+)"$', fm).group(1)
        self.assertLess(len(desc), 1024)
        self.assertIn("landing page", desc)
        self.assertRegex(fm, r'(?m)^\s+version: "\d+\.\d+\.\d+"$')

    def test_plugin_version_equals_skill_version(self):
        manifest = os.path.join(os.path.dirname(SKILL), ".claude-plugin", "plugin.json")
        if not os.path.exists(manifest):
            self.skipTest("installed without its group folder; no plugin.json to compare")
        fm, _ = self.frontmatter()
        version = re.search(r'(?m)^\s+version: "([^"]+)"$', fm).group(1)
        with open(manifest, encoding="utf-8") as f:
            plugin = json.load(f)
        self.assertEqual(plugin["version"], version)
        self.assertIn("./rexify", plugin["skills"])

    def test_changelog_has_the_version(self):
        fm, _ = self.frontmatter()
        version = re.search(r'(?m)^\s+version: "([^"]+)"$', fm).group(1)
        self.assertIn(f"## [{version}]", self.read("CHANGELOG.md"))

    def test_paths_named_in_skill_md_exist(self):
        _, text = self.frontmatter()
        paths = set(re.findall(r"`((?:scripts|references|assets)/[^`\s]+)`", text))
        self.assertTrue(paths)
        for p in paths:
            self.assertTrue(os.path.exists(os.path.join(SKILL, p)), p)

    def test_files_stay_readable(self):
        for root, _, files in os.walk(SKILL):
            for name in files:
                if name.endswith((".md", ".py", ".js", ".html", ".css", ".json")):
                    with open(os.path.join(root, name), encoding="utf-8") as f:
                        self.assertLess(sum(1 for _ in f), 2000, name)

    def test_assets_and_scripts_hold_no_borrowed_branding(self):
        banned = re.compile(r"\b(rex|ghostty|superlogical|hashimoto)\b", re.I)
        for top in ("assets", "scripts"):
            for root, _, files in os.walk(os.path.join(SKILL, top)):
                for name in files:
                    with open(os.path.join(root, name), encoding="utf-8", errors="ignore") as f:
                        m = banned.search(f.read())
                    self.assertIsNone(m, f"{name}: {m and m.group(0)}")

    def test_template_and_mockups_load_nothing_from_the_network(self):
        for top in (TEMPLATE_DIR, MOCKUPS_DIR):
            for root, _, files in os.walk(top):
                for name in files:
                    with open(os.path.join(root, name), encoding="utf-8") as f:
                        text = f.read()
                    self.assertNotRegex(text, r"(src|href)=\"https?://|url\(\s*['\"]?https?://|@import", name)


if __name__ == "__main__":
    unittest.main()
