"""Tests for rexify's page options: --mobile, the dark/light switch and --persona.

Run with the rest, from the repository root:
    python3 -m unittest discover -s skills/web/landing/rexify/tests -p 'test_*.py'
"""
import json
import os
import re
import subprocess
import tempfile
import unittest

from test_scripts import (  # noqa: E402
    load,
    example_copy,
    example_images,
    write_tree,
    TINY_PNG,
    run,
    SCRIPTS,
    SKILL,
    TEMPLATE_DIR,
    has_node,
    has_playwright,
)


class MobileOptionTest(unittest.TestCase):
    """--mobile=false leaves the device demo (hero.device: a phone or an icon tile) out of the
    page, so a project with nothing to show on a phone gets a two-pane hero."""

    def setUp(self):
        self.b = load("build_page")
        self.dir = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.dir.name, "landing")

    def tearDown(self):
        self.dir.cleanup()

    def hero(self):
        with open(os.path.join(self.out, "index.html"), encoding="utf-8") as f:
            page = f.read()
        return page[page.index('data-section="hero"'):page.index('data-section="intro"')]

    def test_device_is_shown_by_default(self):
        self.b.build(example_copy(), self.out, layout="panels")
        self.assertIn("pane--aside", self.hero())
        self.assertIn('src="img/phone.png"', self.hero())

    def test_mobile_false_drops_the_device_pane(self):
        self.b.build(example_copy(), self.out, layout="panels", mobile=False)
        self.assertNotIn("pane--aside", self.hero())
        self.assertNotIn('src="img/phone.png"', self.hero())
        self.assertIn("pane--stage", self.hero(), "the stage stays")

    def test_mobile_false_drops_it_from_the_stacked_page_too(self):
        self.b.build(example_copy(), self.out, mobile=False)
        self.assertNotIn('src="img/phone.png"', self.hero())

    def test_lint_does_not_ask_for_a_device_it_leaves_out(self):
        copy = example_copy()
        for src in example_images(copy):
            if src != "img/phone.png":
                write_tree(self.out, {src: TINY_PNG})
        self.b.build(copy, self.out, layout="panels", mobile=False)
        self.assertEqual([p for p in self.b.lint(copy, self.out, mobile=False) if "phone.png" in p], [])
        self.assertTrue([p for p in self.b.lint(copy, self.out) if "phone.png" in p])

    def test_cli(self):
        copy_path = os.path.join(self.dir.name, "copy.json")
        with open(copy_path, "w") as f:
            json.dump(example_copy(), f)
        r = run("python3", os.path.join(SCRIPTS, "build_page.py"), copy_path, "--out", self.out,
                "--layout", "panels", "--mobile=false")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("pane--aside", self.hero())
        r = run("python3", os.path.join(SCRIPTS, "build_page.py"), copy_path, "--out", self.out,
                "--layout", "panels", "--mobile=true")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("pane--aside", self.hero())
        r = run("python3", os.path.join(SCRIPTS, "build_page.py"), copy_path, "--out", self.out, "--mobile=maybe")
        self.assertEqual(r.returncode, 2)

    def test_skill_documents_it(self):
        with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as f:
            self.assertIn("`--mobile`", f.read())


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


if __name__ == "__main__":
    unittest.main()
