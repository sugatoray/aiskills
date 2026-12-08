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


class HonestFactsTest(unittest.TestCase):
    """Found on a real repo: badge links read as its intro, a pip command for a project that is
    not on PyPI, and an HTML app whose screens went unnoticed."""

    def setUp(self):
        self.a = load("analyse_repo")
        self.dir = tempfile.TemporaryDirectory()
        self.repo = self.dir.name

    def tearDown(self):
        self.dir.cleanup()

    def test_intro_skips_comments_and_link_definitions(self):
        write_tree(self.repo, {"README.md": (
            "# Deckdiff\n\n<!-- markdownlint-disable -->\n[![v](https://x/badge.svg)][#npm]\n"
            "<!---\n[#hidden]: https://x/hidden.svg\n--->\n[#npm]: https://npmjs.com/deckdiff\n\n"
            "Compare two decks, slide by slide.\n")})
        self.assertEqual(self.a.analyse(self.repo)["readme_intro"]["value"], "Compare two decks, slide by slide.")

    def test_intro_skips_an_alert_box(self):
        write_tree(self.repo, {"README.md": "# Deckdiff\n\n---\n\n> [!warning]\n> **EARLY STAGE.**\n\n---\n\n"
                               "## What is it?\n\nCompare two decks, slide by slide.\n"})
        self.assertEqual(self.a.analyse(self.repo)["readme_intro"]["value"], "Compare two decks, slide by slide.")

    def test_no_pip_install_for_a_pyproject_with_nothing_to_install(self):
        write_tree(self.repo, {"pyproject.toml": '[project]\nname = "deckdiff"\n'
                               'description = "Add your description here"\ndependencies = ["python-pptx"]\n',
                               "README.md": "# Deckdiff\n\nCompare decks.\n\n```bash\nnpx deckdiff\n```\n"})
        facts = self.a.analyse(self.repo)
        self.assertEqual(facts["install"], [])
        self.assertNotIn("description", facts, "a uv placeholder is not a description")

    def test_pip_install_when_the_readme_says_so(self):
        write_tree(self.repo, {"pyproject.toml": '[project]\nname = "deckdiff"\n',
                               "README.md": "# Deckdiff\n\nDecks.\n\n```bash\npip install deckdiff\n```\n"})
        self.assertIn("pip install deckdiff", [e["value"] for e in self.a.analyse(self.repo)["install"]])

    def test_an_html_app_in_the_package_is_a_screen(self):
        write_tree(self.repo, {"package.json": json.dumps({"name": "deckdiff", "bin": {"deckdiff": "bin/cli.js"},
                                                          "files": ["bin", "src/app/index.html"]})})
        self.assertEqual([e["source"] for e in self.a.analyse(self.repo)["ui"]], ["package.json"])

    def test_screenshots_of_its_screens_are_a_screen(self):
        write_tree(self.repo, {"docs/assets/deckdiff_demo_1.png": "x", "docs/assets/logo.png": "x"})
        ui = self.a.analyse(self.repo)["ui"]
        self.assertEqual([e["source"] for e in ui], ["docs/assets/deckdiff_demo_1.png"])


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
