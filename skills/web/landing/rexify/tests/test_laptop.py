"""Tests for how a panels page reads on a laptop (1280x800 and up): the wide hero, the
section type scale, split sections, the walkthrough with its own shot, legible shots and
nothing shown twice.

Run with the rest, from the repository root:
    python3 -m unittest discover -s skills/web/landing/rexify/tests -p 'test_*.py'
"""
import json
import os
import re
import shutil
import tempfile
import unittest

from test_scripts import (  # noqa: E402
    FLOW,
    RENDER,
    REVIEW,
    SKILL,
    example_copy,
    example_images,
    has_playwright,
    load,
    png_first_pixel,
    probe_page,
    run,
    solid_png,
)

HAS_PLAYWRIGHT = has_playwright()

# Real (small) images, so shots keep their shape in the layout.
# The hero is full size (a 2x render of a 1600x900 mockup): the stage never enlarges a shot.
SIZES = {"img/hero.png": (3200, 1800), "img/wallpaper.png": (320, 160), "img/term.png": (260, 160),
         "img/code.png": (400, 112)}


def laptop_copy(mobile_media=True):
    copy = example_copy()
    copy["walkthrough"]["media"] = {"src": "img/term.png", "alt": "A terminal running the steps"}
    if mobile_media:
        copy["walkthrough"].pop("diagram", None)
    return copy


def fast_png(path, w, h, rgb):
    """A w x h PNG of one colour, quick enough for full-size shots."""
    import struct
    import zlib
    row = b"\x00" + bytes(rgb) * w

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(row * h)) + chunk(b"IEND", b""))


def write_images(out, copy):
    for src in example_images(copy):
        path = os.path.join(out, src)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        w, h = SIZES.get(src, (64, 64))
        fast_png(path, w, h, (40, 44, 52))


def rect(sel):
    return (f"(() => {{ const e = document.querySelector({json.dumps(sel)}); if (!e) return null;"
            " const r = e.getBoundingClientRect(); return {l: r.left, r: r.right, t: r.top, b: r.bottom,"
            " w: r.width, h: r.height}; })()")


def font(sel):
    return f"parseFloat(getComputedStyle(document.querySelector({json.dumps(sel)})).fontSize)"


class LaptopBase(unittest.TestCase):
    def setUp(self):
        self.b = load("build_page")
        self.dir = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.dir.name, "landing")

    def tearDown(self):
        self.dir.cleanup()

    def page(self):
        with open(os.path.join(self.out, "index.html"), encoding="utf-8") as f:
            return f.read()

    def built(self, copy=None, **kw):
        copy = copy or laptop_copy()
        write_images(self.out, copy)
        kw.setdefault("layout", "panels")
        self.b.build(copy, self.out, **kw)
        return copy

    def probe(self, script, width=1280, height=800):
        return probe_page(os.path.join(self.out, "index.html"), script, width, height)


class WideHeroMarkupTest(LaptopBase):
    def hero(self):
        page = self.page()
        return page[page.index('<section class="hero'):page.index('data-section="intro"')]

    def test_no_device_gives_the_wide_hero(self):
        self.built(mobile=False)
        self.assertIn("hero--wide", self.hero())
        self.built()
        self.assertNotIn("hero--wide", self.hero(), "with a device the hero keeps three panes")

    def test_the_pitch_drops_its_icon_when_the_nav_carries_the_logo(self):
        copy = laptop_copy()
        copy["nav"]["logo"] = {"src": "img/badge.png", "alt": ""}
        self.built(copy, mobile=False)
        self.assertNotIn("hero__icon", self.hero(), "the logo is in the nav already")
        self.built(laptop_copy(), mobile=False)
        self.assertIn("hero__icon", self.hero(), "without a nav logo the icon stays")


@unittest.skipUnless(HAS_PLAYWRIGHT, "needs Node, Playwright and Chromium")
class WideHeroLayoutTest(LaptopBase):
    def test_at_1280_the_pitch_is_a_row_above_a_full_width_stage(self):
        self.built(mobile=False)
        r = self.probe("return { hero: " + rect(".hero--wide") + ", pitch: " + rect(".pane--pitch")
                       + ", stage: " + rect(".pane--stage") + ", shot: " + rect(".pane--stage .pane__shot")
                       + ", h1: " + rect(".hero__title") + ", lead: " + rect(".hero__lead")
                       + ", size: " + font(".hero__title")
                       + ", lh: parseFloat(getComputedStyle(document.querySelector('.hero__title')).lineHeight)"
                       + ", btns: [...document.querySelectorAll('.pane--pitch .btn')].map(b => b.getBoundingClientRect().top) };")
        self.assertGreater(r["pitch"]["w"], 0.95 * r["hero"]["w"], "the pitch spans the hero")
        self.assertGreaterEqual(r["stage"]["t"], r["pitch"]["b"], "the stage sits below the pitch")
        self.assertGreater(r["stage"]["w"], 0.95 * r["hero"]["w"], "the stage spans the hero")
        self.assertGreaterEqual(r["size"], 56, "a headline that leads the page")
        self.assertLessEqual(round(r["h1"]["h"] / r["lh"]), 2, "the headline takes two lines at most")
        self.assertGreaterEqual(r["lead"]["l"], r["h1"]["r"] - 1, "the lead sits beside the headline")
        self.assertEqual(len(set(round(t) for t in r["btns"])), 1, "the buttons share one row")
        self.assertLess(r["h1"]["t"], 320, "the headline is on the first screen, near the top")
        self.assertLess(r["stage"]["t"], 360, "the product starts in the top half of the first screen")
        self.assertGreaterEqual(r["shot"]["l"], r["stage"]["l"])
        self.assertLessEqual(r["shot"]["r"], r["stage"]["r"], "the shot is shown whole, not cropped")


    def test_the_stage_fits_the_window_at_any_desktop_size(self):
        self.built(mobile=False)
        for w, h in [(1280, 800), (1440, 900), (2000, 1100), (2560, 1300), (1920, 900)]:
            r = self.probe("return { stage: " + rect(".pane--stage") + ", shot: " + rect(".pane--stage .pane__shot")
                           + ", nav: document.querySelector('.nav').getBoundingClientRect().height, vh: innerHeight };", w, h)
            self.assertLessEqual(r["stage"]["h"], r["vh"] - r["nav"] + 1,
                                 f"at {w}x{h} the stage is taller than the window below the nav")
            self.assertGreaterEqual(r["shot"]["l"], r["stage"]["l"] - 1)
            self.assertLessEqual(r["shot"]["r"], r["stage"]["r"] + 1)
            self.assertLessEqual(r["shot"]["b"], r["stage"]["b"] + 1, f"at {w}x{h} the shot spills out of the stage")
            self.assertGreater(r["shot"]["w"], 0.55 * r["stage"]["w"], f"at {w}x{h} the shot still leads the stage")

    def test_on_a_phone_the_wide_hero_shows_its_shot_whole(self):
        self.built(mobile=False)
        r = self.probe("return { stage: " + rect(".pane--stage") + ", shot: " + rect(".pane--stage .pane__shot") + " };",
                       390, 844)
        self.assertGreaterEqual(r["shot"]["l"], r["stage"]["l"])
        self.assertLessEqual(r["shot"]["r"], r["stage"]["r"], "a story shot cropped to a corner shows nothing")


@unittest.skipUnless(HAS_PLAYWRIGHT, "needs Node, Playwright and Chromium")
class SectionLayoutTest(LaptopBase):
    def test_section_titles_lead_and_leads_follow(self):
        self.built()
        r = self.probe("return { h2: " + font(".features h2") + ", lead: " + font(".features .block__head p") + " };")
        self.assertGreaterEqual(r["h2"], 1.5 * r["lead"], r)

    def test_copy_sections_split_title_and_content(self):
        self.built()
        r = self.probe("return { head: " + rect(".features .block__head") + ", card: " + rect(".features .card")
                       + ", ghead: " + rect(".grid .block__head") + ", gcard: " + rect(".grid .card") + " };")
        self.assertGreaterEqual(r["card"]["l"], r["head"]["r"], "features: title left, items right")
        self.assertGreaterEqual(r["gcard"]["l"], r["ghead"]["r"], "details: title left, items right")

    def test_split_sections_end_with_their_content(self):
        self.built()
        r = self.probe("return ['.features', '.grid'].map(s => { const sec = document.querySelector(s);"
                       " const kids = [...sec.children].map(k => k.getBoundingClientRect().bottom);"
                       " return [sec.getBoundingClientRect().bottom - Math.max(...kids),"
                       " parseFloat(getComputedStyle(sec).paddingBottom)]; });")
        for gap, pad in r:
            self.assertLessEqual(gap, pad + 2, "no empty rows under the content")

    def test_the_details_share_one_alignment(self):
        self.built()
        r = self.probe("return [getComputedStyle(document.querySelector('.grid .card')).textAlign,"
                       " getComputedStyle(document.querySelector('.detail-grid')).textAlign];")
        self.assertEqual(len({a.replace("start", "left") for a in r}), 1, r)

    def test_the_walkthrough_puts_its_shot_beside_the_steps(self):
        self.built()
        r = self.probe("return { steps: " + rect(".walkthrough .steps") + ", media: " + rect(".walkthrough__media")
                       + ", code: Math.max(...[...document.querySelectorAll('.walkthrough .code')]"
                       ".map(c => c.getBoundingClientRect().width)) };")
        self.assertGreaterEqual(r["media"]["l"], r["steps"]["r"], "the shot is beside the steps")
        self.assertLessEqual(r["code"], 600, "code boxes fit their commands, not the panel")

    def test_code_boxes_stay_narrow_without_a_shot_too(self):
        copy = laptop_copy()
        del copy["walkthrough"]["media"]
        self.built(copy)
        r = self.probe("return Math.max(...[...document.querySelectorAll('.walkthrough .code')]"
                       ".map(c => c.getBoundingClientRect().width));")
        self.assertLessEqual(r, 720)

    def test_the_fullbleed_shot_leaves_room_on_screen(self):
        self.built()
        r = self.probe("return " + rect(".fullbleed img, .fullbleed video") + ";")
        self.assertLessEqual(r["h"], 0.62 * 800 + 1)


class WalkthroughMediaTest(LaptopBase):
    def test_media_is_rendered_with_its_video(self):
        copy = laptop_copy()
        copy["walkthrough"]["media"]["video"] = "video/term.mp4"
        write_images(self.out, copy)
        self.b.build(copy, self.out, layout="panels")
        page = self.page()
        self.assertIn('walkthrough__media"', page)
        self.assertRegex(page, r'<video[^>]*src="video/term.mp4"[^>]*poster="img/term.png"')
        self.assertIn("walkthrough--media", page)

    def test_lint_checks_its_image(self):
        copy = laptop_copy()
        problems = self.b.lint(copy, self.out)
        self.assertTrue([p for p in problems if p.startswith("walkthrough.media")], problems)


class ShotMarkupTest(LaptopBase):
    def test_shots_carry_their_design_size(self):
        copy = laptop_copy()
        copy["hero"]["image"].update({"text_px": 15, "design_width": 1600})
        self.built(copy, mobile=False)
        page = self.page()
        self.assertRegex(page, r'class="pane__shot"[^>]*data-shot data-text="15" data-width="1600"')
        self.assertRegex(page, r'class="callout__art"[^>]*data-shot')
        self.assertRegex(page, r'walkthrough__media[^>]*>\s*<img[^>]*data-shot')
        self.assertNotRegex(page, r'class="pane__backdrop[^"]*"[^>]*data-shot', "backdrops are decoration")

    def test_no_stray_keys_leak_into_shots(self):
        self.built(mobile=False)
        self.assertNotRegex(self.page(), r'data-(text|width)=""')


class ShownTwiceTest(LaptopBase):
    def test_lint_flags_a_shot_used_twice(self):
        copy = laptop_copy()
        copy["walkthrough"]["media"] = dict(copy["hero"]["image"])
        problems = self.b.lint(copy, self.out)
        self.assertTrue([p for p in problems if "shown twice" in p and "img/hero.png" in p], problems)

    def test_a_video_used_twice_is_flagged_too(self):
        copy = laptop_copy()
        copy["hero"]["image"]["video"] = "video/a.mp4"
        copy["walkthrough"]["media"]["video"] = "video/a.mp4"
        self.assertTrue([p for p in self.b.lint(copy, self.out) if "shown twice" in p and "video/a.mp4" in p])

    def test_icons_may_repeat(self):
        problems = self.b.lint(laptop_copy(), self.out)
        self.assertEqual([p for p in problems if "shown twice" in p], [])


class FooterTest(LaptopBase):
    def test_the_maker_is_not_printed_twice(self):
        self.built()
        footer = self.page().split('data-section="footer"')[1]
        self.assertEqual(footer.count("Tidewatch contributors"), 1, footer)

    def test_a_maker_not_in_the_copyright_stays(self):
        copy = laptop_copy()
        copy["footer"]["copyright"] = "© 2026"
        self.built(copy)
        self.assertIn("footer__maker", self.page())


@unittest.skipUnless(HAS_PLAYWRIGHT, "needs Node, Playwright and Chromium")
class LegibilityReviewTest(LaptopBase):
    """review.js fails a shot whose text would read below 11px at a laptop width."""

    def review(self, widths="1280"):
        shots = os.path.join(self.dir.name, "review")
        r = run("node", REVIEW, os.path.join(self.out, "index.html"), "--out-dir", shots, "--widths", widths)
        with open(os.path.join(shots, "review.json")) as f:
            return r, json.load(f)

    def page_with(self, width_css, attrs):
        os.makedirs(os.path.join(self.out, "img"), exist_ok=True)
        solid_png(os.path.join(self.out, "img", "shot.png"), 400, 200, (30, 30, 30))
        with open(os.path.join(self.out, "index.html"), "w") as f:
            f.write(f'<!doctype html><body style="margin:0"><img src="img/shot.png" alt="a shot" '
                    f'style="width:{width_css}px" {attrs}></body>')

    def test_a_shrunk_shot_fails(self):
        self.page_with(100, "data-shot")  # design 200px, shown at 100: 16px text reads as 8px
        r, report = self.review()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertTrue(report["widths"][0]["smallShots"], report)
        self.assertIn("text", r.stdout)

    def test_a_shot_at_reading_size_passes(self):
        self.page_with(180, "data-shot")
        r, report = self.review()
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_design_size_and_text_size_count(self):
        self.page_with(100, 'data-shot data-text="24" data-width="200"')  # 24px at 0.5 = 12px
        r, _ = self.review()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.page_with(100, 'data-shot data-width="400"')  # 16px at 0.25 = 4px
        r, _ = self.review()
        self.assertEqual(r.returncode, 1, r.stdout)

    def test_tablets_and_phones_are_not_held_to_it(self):
        self.page_with(100, "data-shot")
        r, _ = self.review("1024,390")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_default_widths_include_a_laptop(self):
        self.page_with(180, "data-shot")
        shots = os.path.join(self.dir.name, "review")
        run("node", REVIEW, os.path.join(self.out, "index.html"), "--out-dir", shots)
        with open(os.path.join(shots, "review.json")) as f:
            self.assertEqual([w["width"] for w in json.load(f)["widths"]], [1440, 1280, 1024, 390])


# A page whose colour is its clock: red = 100 * t, so a frame's first pixel tells its time.
CLOCK_PAGE = ("<!doctype html><body style='margin:0'><script>{start}window.setT = t => {{"
              " document.body.style.background = `rgb(${{Math.round(100 * t)}},0,0)`; }};</script></body>")


@unittest.skipUnless(HAS_PLAYWRIGHT and shutil.which("ffmpeg"), "needs Playwright and ffmpeg")
class LoopStartTest(unittest.TestCase):
    """A loop can open on any moment: --start (or the page's LOOP_START) is frame 0 and
    the poster, so a hero loop opens on its finished picture instead of an empty stage."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.d = self.dir.name

    def tearDown(self):
        self.dir.cleanup()

    def loop(self, start_js="", *args):
        page = os.path.join(self.d, "clock.html")
        with open(page, "w") as f:
            f.write(CLOCK_PAGE.format(start=start_js))
        r = run("node", RENDER, page, "--loop", "--duration", "1", "--fps", "4", "--width", "64", "--height", "36",
                "--out-dir", self.d, *args)
        self.assertEqual(r.returncode, 0, r.stderr)
        return png_first_pixel(os.path.join(self.d, "clock.poster.png"))[0]

    def test_frame_zero_by_default(self):
        self.assertEqual(self.loop(), 0)

    def test_start_moves_frame_zero(self):
        self.assertEqual(self.loop("", "--start", "1.5"), 150)

    def test_the_page_can_name_its_start(self):
        self.assertEqual(self.loop("window.LOOP_START = 2;"), 200)
        self.assertEqual(self.loop("window.LOOP_START = 2;", "--start", "0.5"), 50, "--start wins")

    def test_start_needs_a_loop_and_a_time(self):
        page = os.path.join(self.d, "p.html")
        with open(page, "w") as f:
            f.write(CLOCK_PAGE.format(start=""))
        self.assertNotEqual(run("node", RENDER, page, "--start", "1").returncode, 0)
        self.assertNotEqual(run("node", RENDER, page, "--loop", "--duration", "1", "--start", "-1").returncode, 0)


@unittest.skipUnless(HAS_PLAYWRIGHT, "needs Node, Playwright and Chromium")
class FlowStartTest(unittest.TestCase):
    def test_the_flow_opens_on_its_finished_picture(self):
        r = probe_page(FLOW, """
            const L = window.LOOP_SECONDS, S = window.LOOP_START;
            const shown = (el) => +getComputedStyle(el).opacity > 0.5;
            window.setT(S);
            const items = [...document.querySelectorAll('[data-fill="items"] > *')];
            const targets = [...document.querySelectorAll('[data-fill="targets"] > *')];
            return { L, S, items: items.filter(shown).length, total: items.length,
              registered: targets.filter(e => e.dataset.state === 'registered').length, targets: targets.length,
              pkg: shown(document.querySelector('[data-fill="package"]')),
              typed: document.querySelector('[data-typed]').textContent,
              full: document.querySelector('[data-fill="command"]').dataset.command };""", 1600, 900)
        self.assertIsInstance(r["S"], (int, float), "flow.html names its LOOP_START")
        self.assertTrue(0 <= r["S"] < r["L"])
        self.assertTrue(r["pkg"])
        self.assertEqual(r["items"], r["total"], "every skill is in the folder")
        self.assertEqual(r["registered"], r["targets"], "every agent has registered")
        self.assertEqual(r["typed"], r["full"], "the whole command is typed")


class StartDocsTest(unittest.TestCase):
    def test_rendering_documents_start(self):
        with open(os.path.join(SKILL, "references", "rendering.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("--start", text)
        self.assertIn("LOOP_START", text)


class PersonaChecksTest(unittest.TestCase):
    def test_the_checklist_covers_laptops_and_repeats(self):
        with open(os.path.join(SKILL, "references", "art-direction.md"), encoding="utf-8") as f:
            text = f.read()
        checks = text.split("## Review checklist", 1)[1].split("\n## ", 1)[0]
        self.assertIn("1280", checks)
        self.assertRegex(checks, r"(?i)shown twice|twice")

    def test_skill_documents_the_new_keys(self):
        with open(os.path.join(SKILL, "references", "copy-format.md"), encoding="utf-8") as f:
            text = f.read()
        for key in ("walkthrough.media", "text_px", "design_width"):
            self.assertIn(key, text)


if __name__ == "__main__":
    unittest.main()


class HeroBelowTheNavTest(unittest.TestCase):
    """The three-pane hero is held to the window below the pinned nav (about 72px), as the
    wide hero is: a 64px allowance left its bottom under the nav on a 720px laptop."""

    def test_the_hero_leaves_room_for_the_nav(self):
        with open(os.path.join(SKILL, "assets", "template", "panels.css"), encoding="utf-8") as f:
            css = f.read()
        self.assertIn("min-height: clamp(560px, calc(100svh - 80px), 900px)", css)

