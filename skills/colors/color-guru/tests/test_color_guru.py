import copy
import json
import os
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile
import unittest

from jsonschema import Draft202012Validator


SKILL = Path(__file__).resolve().parents[1]
CLI = SKILL / "scripts" / "color_guru.py"
SCHEMA = SKILL / "references" / "palette.schema.json"
EXAMPLES = SKILL / "assets" / "examples" / "color_guru_examples.html"
REFERENCE = {
    "Midnight Emerald": "071D16 0E3B2E 174D38 2E7D5B 5EBE97 D6F7E8",
    "Blood Moon": "240A12 4A1020 7A1F3D B52D50 E87991 F9D5DE",
    "Cyber Abyss": "080F24 102B55 164B9A 2879D0 72B9F5 D9EEFF",
    "Toxic Fallout": "0F1F17 263D20 4B681F 83A82D C5E66B F1FFD5",
    "Void Purple": "160D24 30164D 54258A 8246C6 B88BE8 EBDDFA",
    "Solar Flare": "241000 542300 914000 D16A08 FFB13B FFE7AE",
    "Neon Requiem": "21091D 50113E 8D1E68 D63B9B F18BCB FBE0F1",
    "Chrome Storm": "101316 282D32 505961 858F99 C1CAD2 F1F4F6",
    "Crimson Eclipse": "1C080D 400D18 70152B A92743 D9687D F2C5CD",
    "Abyssal Teal": "061B20 0A3540 116071 168D9D 65C6CE D5F4F2",
}


def run(*args, check=True):
    return subprocess.run([sys.executable, str(CLI), *args], text=True,
                          capture_output=True, check=check)


def luminance(value):
    channels = [int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return sum(weight * (x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4)
               for weight, x in zip((.2126, .7152, .0722), channels))


class ColorGuruTests(unittest.TestCase):
    def test_default_ramps_preserve_color_and_are_repeatable(self):
        output = run("--create", "--refcolor=#3a8", "--output=json").stdout
        self.assertEqual(output, run("--create", "--refcolor=33aa88", "--json").stdout)
        document = json.loads(output)
        self.assertEqual(document["referenceColor"], "#33AA88")
        self.assertEqual([p["id"] for p in document["palettes"]], ["signature", "muted", "vivid"])
        self.check_ramps(document, 6)

    def check_ramps(self, document, steps):
        ramps = set()
        for palette in document["palettes"]:
            swatches = palette["swatches"]
            colors = [s["hex"] for s in swatches]
            self.assertEqual(len(set(colors)), steps)
            self.assertIn(document["referenceColor"], colors)
            self.assertEqual(list(map(luminance, colors)), sorted(map(luminance, colors)))
            ramps.add(tuple(colors))
            for swatch in swatches:
                fg, bg = sorted((luminance(swatch["labelColor"]), luminance(swatch["hex"])))
                self.assertAlmostEqual(swatch["contrastRatio"], (bg + .05) / (fg + .05), places=3)
                self.assertGreaterEqual(swatch["contrastRatio"], 4.5)
        self.assertEqual(len(ramps), len(document["palettes"]))

    def test_extremes_neutrals_and_random_colors_support_all_step_counts(self):
        sys.path.insert(0, str(CLI.parent))
        from color_guru import PROFILES, generate
        rng = random.Random(843)
        colors = ["#000000", "#FFFFFF", "#010101", "#FEFEFE", "#888888", "#0000FF",
                  "#00FF00", "#FF0000", "#FFFF00"] + [f"#{rng.randrange(1 << 24):06X}" for _ in range(30)]
        for value in colors:
            for steps in range(3, 13):
                with self.subTest(value=value, steps=steps):
                    self.check_ramps(generate(value, steps, PROFILES), steps)

    def test_named_variants_select_in_requested_order(self):
        data = json.loads(run("--create", "--refcolor=2879D0", "--steps=9",
                              "--variants=vivid,muted", "--json").stdout)
        self.assertEqual([p["id"] for p in data["palettes"]], ["vivid", "muted"])
        self.check_ramps(data, 9)

    def test_examples_preserve_all_sixty_colors_and_attribution(self):
        data = json.loads(run("--examples", "--json").stdout)
        self.assertEqual(data["source"]["creator"], "@uiuxaadi")
        self.assertIn("DgczdayGCt4", data["source"]["url"])
        self.assertEqual([p["name"] for p in data["palettes"]], list(REFERENCE))
        for p in data["palettes"]:
            self.assertEqual([s["hex"] for s in p["swatches"]],
                             ["#" + x for x in REFERENCE[p["name"]].split()])

    def test_schema_validates_both_modes_and_rejects_invalid_documents(self):
        schema = json.loads(SCHEMA.read_text())
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        generated = json.loads(run("--create", "--refcolor=112233", "--json").stdout)
        examples = json.loads(run("--examples", "--json").stdout)
        for data in (generated, examples):
            validator.validate(data)
        invalid = copy.deepcopy(generated)
        invalid["palettes"][0]["swatches"][0]["hex"] = "blue"
        self.assertFalse(validator.is_valid(invalid))
        invalid = copy.deepcopy(generated)
        invalid["palettes"][0]["swatches"] = invalid["palettes"][0]["swatches"][:2]
        self.assertFalse(validator.is_valid(invalid))
        invalid = copy.deepcopy(examples)
        del invalid["source"]
        self.assertFalse(validator.is_valid(invalid))
        self.assertFalse(validator.is_valid(dict(generated, source=examples["source"])))

    def test_invalid_or_conflicting_options_fail_with_no_payload(self):
        cases = [
            (("--create",), "refcolor"),
            (("--create", "--refcolor=#1234"), "hex"),
            (("--examples", "--steps=6"), "create"),
            (("--create", "--examples"), "not allowed"),
            (("--examples", "--json", "--output=html"), "conflict"),
            (("--create", "--refcolor=123", "--steps=13"), "3"),
            (("--create", "--refcolor=123", "--variants=vivid,vivid"), "unique"),
            (("--create", "--refcolor=123", "--variants=rainbow"), "variants"),
        ]
        for args, diagnostic in cases:
            with self.subTest(args=args):
                result = run(*args, check=False)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn(diagnostic, result.stderr.lower())

    def test_html_embeds_identical_machine_readable_data(self):
        def embedded(html):
            match = re.search(r'<script type="application/json" id="palette-data">(.*?)</script>',
                              html, re.S)
            self.assertIsNotNone(match)
            return json.loads(match[1])

        html = run("--examples").stdout
        self.assertEqual(embedded(html), json.loads(run("--examples", "--json").stdout))
        self.assertEqual(EXAMPLES.read_text(), html)
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "palette.json"
            args = ("--create", "--refcolor=abc", "--json")
            self.assertEqual(run(*args, "--file", str(target)).stdout, "")
            self.assertEqual(json.loads(target.read_text()), json.loads(run(*args).stdout))
        args = ("--create", "--refcolor=abc")
        self.assertEqual(embedded(run(*args).stdout), json.loads(run(*args, "--json").stdout))

    def test_group_registration_matches_skill(self):
        root = SKILL.parents[2]
        marketplace = json.loads((root / ".claude-plugin/marketplace.json").read_text())
        self.assertEqual([p["source"] for p in marketplace["plugins"]
                          if p["name"] == "colors-skills"], ["./colors"])
        group = json.loads((SKILL.parent / ".claude-plugin/plugin.json").read_text())
        self.assertEqual(group["skills"], ["./color-guru"])
        self.assertIn("name: color-guru", (SKILL / "SKILL.md").read_text())


@unittest.skipUnless(os.getenv("COLOR_GURU_BROWSER"), "set COLOR_GURU_BROWSER=1 to run Chromium")
class BrowserTests(unittest.TestCase):
    def test_touch_keyboard_copy_download_and_no_script_fallback(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as playwright:
            executable = os.getenv("CHROMIUM")
            browser = playwright.chromium.launch(executable_path=executable)
            gallery_url = "https://color-guru.test/"
            gallery_html = EXAMPLES.read_text()

            def offline_page(route):
                if route.request.url.split("#", 1)[0] == gallery_url:
                    route.fulfill(content_type="text/html", body=gallery_html)
                else:
                    route.abort()

            for viewport, mobile in (({"width": 390, "height": 844}, True),
                                     ({"width": 1280, "height": 900}, False)):
                context = browser.new_context(viewport=viewport, is_mobile=mobile, has_touch=mobile)
                page = context.new_page()
                errors = []
                page.on("pageerror", lambda error: errors.append(error))
                page.route("**/*", offline_page)
                page.goto(gallery_url)
                tabs = page.get_by_role("tab")
                self.assertEqual(tabs.count(), 10)
                self.assertEqual(page.get_by_role("tabpanel").count(), 1)
                self.assertTrue(page.get_by_role("heading", name="Midnight Emerald").is_visible())
                self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), viewport["width"])
                if mobile:
                    tabs.nth(4).tap()
                else:
                    tabs.first.focus()
                    tabs.first.press("ArrowDown")
                    self.assertEqual(tabs.nth(1).get_attribute("aria-selected"), "true")
                    tabs.nth(1).press("End")
                    self.assertEqual(tabs.last.get_attribute("aria-selected"), "true")
                    tabs.nth(4).click()
                self.assertTrue(page.get_by_role("heading", name="Void Purple").is_visible())
                page.evaluate("""Object.defineProperty(navigator, 'clipboard', {
                    value: {writeText: async text => { window.copiedText = text; }}
                })""")
                page.get_by_role("button", name="Copy #160D24").click()
                self.assertEqual(page.evaluate("window.copiedText"), "#160D24")
                self.assertEqual(page.get_by_role("status").inner_text(), "Copied #160D24")
                page.get_by_role("button", name="Show all palettes").click()
                self.assertEqual(page.get_by_role("heading", level=2).count(), 10)
                page.get_by_role("link", name="Void Purple").click()
                self.assertTrue(page.url.endswith("#void-purple"))
                with page.expect_download() as event:
                    page.get_by_role("button", name="Download JSON").click()
                self.assertEqual(len(json.loads(event.value.path().read_text())["palettes"]), 10)
                self.assertEqual(errors, [])
                context.close()
            fallback = browser.new_page(java_script_enabled=False)
            fallback.route("**/*", offline_page)
            fallback.goto(gallery_url)
            self.assertTrue(fallback.get_by_role("heading", name="Abyssal Teal").is_visible())
            self.assertEqual(fallback.get_by_role("heading", level=2).count(), 10)
            browser.close()
