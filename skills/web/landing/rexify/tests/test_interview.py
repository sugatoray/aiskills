"""Tests for interview.py, the questions rexify asks before it designs, and for
build_page.py --answers, which builds from the answers.

Run with the rest, from the repository root:
    python3 -m unittest discover -s skills/web/landing/rexify/tests -p 'test_*.py'
"""
import json
import os
import tempfile
import unittest

from test_scripts import SKILL, example_copy, example_images, load, run, write_tree, TINY_PNG  # noqa: E402

INTERVIEW = os.path.join(SKILL, "scripts", "interview.py")
BUILD = os.path.join(SKILL, "scripts", "build_page.py")


def facts(**extra):
    f = {"name": [{"value": "Tidewatch", "source": "package.json"}],
         "description": [{"value": "Follow log folders.", "source": "package.json"}],
         "commands": [{"value": "tidewatch", "source": "package.json"}],
         "platforms": [{"value": "Linux", "source": ".github/workflows/ci.yml"}],
         "languages": [{"value": "JavaScript", "source": "package.json"}]}
    f.update(extra)
    return f


class InterviewTest(unittest.TestCase):
    def setUp(self):
        self.i = load("interview")
        self.dir = tempfile.TemporaryDirectory()
        self.answers = os.path.join(self.dir.name, "landing", "answers.json")

    def tearDown(self):
        self.dir.cleanup()

    def start(self, f=None):
        return self.i.start(f or facts(), self.answers)

    def test_every_question_is_plain_and_has_a_reason(self):
        doc = self.start()
        keys = [q["key"] for q in doc["questions"]]
        for key in ("audience", "mode", "switch", "layout", "mobile", "references", "loops", "single_file"):
            self.assertIn(key, keys)
        for q in doc["questions"]:
            self.assertTrue(q["question"].endswith("?"), q)
            self.assertIn("why", q)
            self.assertIsNone(q["answer"])
            for word in ("--", "copy.json", "data-", "panels--"):
                self.assertNotIn(word, q["question"], "asked in plain words")

    def test_suggestions_come_from_the_facts(self):
        q = {x["key"]: x for x in self.start()["questions"]}
        self.assertEqual(q["mobile"]["suggestion"], "no")
        self.assertIn("no mobile app", q["mobile"]["why"])
        self.assertEqual(q["mode"]["suggestion"], "dark")
        self.assertIsNone(q["audience"]["suggestion"], "only the owner knows the audience")

    def test_a_mobile_project_suggests_the_phone(self):
        f = facts(platforms=[{"value": "iOS", "source": "ios/App.xcodeproj"}])
        q = {x["key"]: x for x in self.start(f)["questions"]}
        self.assertEqual(q["mobile"]["suggestion"], "yes")
        self.assertIn("iOS", q["mobile"]["why"])

    def test_answers_are_checked_and_kept(self):
        self.start()
        self.i.answer(self.answers, {"mode": "light", "audience": "people who read logs all day"})
        with self.assertRaises(SystemExit) as e:
            self.i.answer(self.answers, {"mode": "purple"})
        self.assertIn("dark", str(e.exception))
        self.start()  # starting again keeps what was answered
        q = {x["key"]: x for x in json.load(open(self.answers))["questions"]}
        self.assertEqual(q["mode"]["answer"], "light")
        self.assertEqual(q["audience"]["answer"], "people who read logs all day")

    def test_open_lists_only_unanswered_questions(self):
        self.start()
        self.i.answer(self.answers, {"mode": "dark"})
        keys = [q["key"] for q in self.i.unanswered(self.answers)]
        self.assertNotIn("mode", keys)
        self.assertIn("audience", keys)

    def test_accept_takes_the_suggestions_but_never_invents_one(self):
        self.start()
        self.i.accept(self.answers)
        left = [q["key"] for q in self.i.unanswered(self.answers)]
        self.assertEqual(left, ["audience"])

    def test_flags_turn_answers_into_build_options(self):
        self.start()
        self.i.answer(self.answers, {"layout": "panels", "mode": "light", "switch": "no", "mobile": "no"})
        self.assertEqual(self.i.flags(self.answers),
                         ["--layout", "panels", "--mode", "light", "--no-switch", "--mobile=false"])

    def test_command_line(self):
        fp = os.path.join(self.dir.name, "facts.json")
        with open(fp, "w") as f:
            json.dump(facts(), f)
        r = run("python3", INTERVIEW, "start", fp, "--out", self.answers)
        self.assertEqual(r.returncode, 0, r.stderr)
        r = run("python3", INTERVIEW, "answer", self.answers, "mode=light", "layout=panels")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = run("python3", INTERVIEW, "ask", self.answers)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Who is the page for", r.stdout)
        self.assertNotIn("dark or light", r.stdout.lower(), "answered questions are not asked again")
        r = run("python3", INTERVIEW, "flags", self.answers)
        self.assertIn("--layout panels --mode light", r.stdout)


class BuildFromAnswersTest(unittest.TestCase):
    def setUp(self):
        self.i = load("interview")
        self.dir = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.dir.name, "landing")
        self.answers = os.path.join(self.out, "answers.json")
        copy = example_copy()
        for src in example_images(copy):
            write_tree(self.out, {src: TINY_PNG})
        self.copy = os.path.join(self.out, "copy.json")
        with open(self.copy, "w") as f:
            json.dump(copy, f)
        self.i.start(facts(), self.answers)

    def tearDown(self):
        self.dir.cleanup()

    def page(self, *extra):
        r = run("python3", BUILD, self.copy, "--out", self.out, "--answers", self.answers, *extra)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        with open(os.path.join(self.out, "index.html"), encoding="utf-8") as f:
            return r, f.read()

    def test_the_answers_choose_the_options(self):
        self.i.answer(self.answers, {"layout": "panels", "mode": "light", "mobile": "no"})
        _, page = self.page()
        self.assertIn('class="panels panels--light"', page)
        self.assertNotIn("pane--aside", page)

    def test_a_flag_on_the_command_line_wins(self):
        self.i.answer(self.answers, {"layout": "panels", "mode": "light"})
        _, page = self.page("--mode", "dark")
        self.assertIn('class="panels"', page)

    def test_unanswered_questions_are_named(self):
        r, _ = self.page()
        self.assertIn("not answered yet", r.stdout + r.stderr)
        self.assertIn("layout", r.stdout + r.stderr)


class InterviewDocsTest(unittest.TestCase):
    def test_skill_asks_before_it_designs(self):
        with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("interview.py", text)
        self.assertLess(text.index("interview.py start"), text.index("**Pitch.**"))
