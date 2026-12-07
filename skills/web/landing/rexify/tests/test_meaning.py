"""Tests for facts that carry meaning, not just values: which commands are one command under
several names (aliases), and whether the project runs on a phone or has screens of its own.
The interview turns aliases into a question (which name the page shows) and the lint keeps
the copy to the chosen name.

Run with the rest, from the repository root:
    python3 -m unittest discover -s skills/web/landing/rexify/tests -p 'test_*.py'
"""
import json
import os
import tempfile
import unittest

from test_scripts import SKILL, example_copy, load, write_tree  # noqa: E402


class AliasesTest(unittest.TestCase):
    def setUp(self):
        self.a = load("analyse_repo")
        self.dir = tempfile.TemporaryDirectory()
        self.repo = self.dir.name

    def tearDown(self):
        self.dir.cleanup()

    def test_npm_names_for_the_same_file_are_aliases(self):
        write_tree(self.repo, {"package.json": json.dumps({
            "name": "@me/longtool", "bin": {"longtool": "bin/cli.js", "lt": "bin/cli.js", "lt-x": "bin/x.js"}})})
        facts = self.a.analyse(self.repo)
        self.assertEqual(facts["aliases"],
                         [{"value": {"names": ["longtool", "lt"], "short": "lt"}, "source": "package.json"}])

    def test_python_scripts_for_the_same_function_are_aliases(self):
        write_tree(self.repo, {"pyproject.toml": '[project]\nname = "longtool"\n[project.scripts]\n'
                               'longtool = "longtool.cli:main"\nltl = "longtool.cli:main"\n'})
        facts = self.a.analyse(self.repo)
        self.assertEqual(facts["aliases"][0]["value"], {"names": ["longtool", "ltl"], "short": "ltl"})

    def test_one_name_each_is_no_alias(self):
        write_tree(self.repo, {"package.json": json.dumps({"name": "t", "bin": {"a": "a.js", "b": "b.js"}})})
        self.assertEqual(self.a.analyse(self.repo)["aliases"], [])


class ShowsTest(unittest.TestCase):
    def setUp(self):
        self.a = load("analyse_repo")
        self.dir = tempfile.TemporaryDirectory()
        self.repo = self.dir.name

    def tearDown(self):
        self.dir.cleanup()

    def test_a_cli_shows_neither(self):
        write_tree(self.repo, {"package.json": json.dumps({"name": "t", "bin": {"t": "t.js"}})})
        facts = self.a.analyse(self.repo)
        self.assertEqual(facts["mobile"], [])
        self.assertEqual(facts["ui"], [])

    def test_mobile_evidence(self):
        write_tree(self.repo, {"ios/App/AppDelegate.swift": "", "android/app/src/main/AndroidManifest.xml": "",
                               "pubspec.yaml": "name: app\n"})
        sources = [f["source"] for f in self.a.analyse(self.repo)["mobile"]]
        self.assertEqual(sorted(sources), ["android/", "ios/", "pubspec.yaml"])

    def test_react_native_is_mobile_and_react_is_a_screen(self):
        write_tree(self.repo, {"package.json": json.dumps({"name": "t", "dependencies": {"react-native": "1", "react": "1"}})})
        facts = self.a.analyse(self.repo)
        self.assertIn("react-native", facts["mobile"][0]["value"])
        self.assertIn("react", facts["ui"][0]["value"])

    def test_electron_is_a_screen(self):
        write_tree(self.repo, {"package.json": json.dumps({"name": "t", "devDependencies": {"electron": "30"}})})
        self.assertIn("electron", self.a.analyse(self.repo)["ui"][0]["value"])

    def test_the_interview_reads_the_mobile_evidence(self):
        write_tree(self.repo, {"ios/App/AppDelegate.swift": ""})
        i = load("interview")
        q = {x["key"]: x for x in i.questions(self.a.analyse(self.repo))}
        self.assertEqual(q["mobile"]["suggestion"], "yes")
        self.assertIn("ios/", q["mobile"]["why"])


class CommandNameTest(unittest.TestCase):
    def setUp(self):
        self.i = load("interview")
        self.b = load("build_page")
        self.dir = tempfile.TemporaryDirectory()
        self.answers = os.path.join(self.dir.name, "answers.json")
        self.facts = {"name": [{"value": "longtool", "source": "package.json"}],
                      "aliases": [{"value": {"names": ["longtool", "lt"], "short": "lt"}, "source": "package.json"}]}

    def tearDown(self):
        self.dir.cleanup()

    def test_aliases_add_a_question_and_suggest_the_short_name(self):
        q = {x["key"]: x for x in self.i.questions(self.facts)}
        self.assertEqual(q["command"]["options"], ["longtool", "lt"])
        self.assertEqual(q["command"]["suggestion"], "lt")
        self.assertTrue(q["command"]["question"].endswith("?"))
        self.assertNotIn("command", [x["key"] for x in self.i.questions({"name": self.facts["name"]})])

    def test_the_lint_keeps_the_copy_to_the_chosen_name(self):
        copy = example_copy()
        copy["walkthrough"]["steps"][0]["code"] = "npm install -g longtool"
        copy["walkthrough"]["steps"][1]["code"] = "longtool watch ./logs"
        copy["walkthrough"]["steps"][2]["code"] = "$ lt replay ./logs/app.log"
        problems = self.b.lint(copy, self.dir.name, command={"use": "lt", "names": ["longtool", "lt"]})
        said = [p for p in problems if "longtool watch" in p]
        self.assertEqual(len(said), 1, problems)
        self.assertIn("lt", said[0])
        self.assertFalse([p for p in problems if "npm install" in p], "installing by package name is fine")

    def test_build_page_lints_with_the_answer(self):
        self.i.start(self.facts, self.answers)
        self.i.answer(self.answers, {"command": "lt"})
        self.assertEqual(self.i.command_choice(self.answers), {"use": "lt", "names": ["longtool", "lt"]})


class MeaningDocsTest(unittest.TestCase):
    def test_facts_schema_documents_the_new_keys(self):
        with open(os.path.join(SKILL, "references", "facts-schema.md"), encoding="utf-8") as f:
            text = f.read()
        for key in ("`aliases`", "`mobile`", "`ui`"):
            self.assertIn(key, text)


if __name__ == "__main__":
    unittest.main()
