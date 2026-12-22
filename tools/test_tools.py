"""Run with: python3 -m unittest discover tools"""
import json
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path

import build_zip
import check

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = "plugins/litigation-workbench"


class CheckerCatches(unittest.TestCase):
    """Break a copy of the repository one way at a time."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name) / "repo"
        shutil.copytree(ROOT, self.root, ignore=shutil.ignore_patterns(".git", "records", "results", "candidates", "__pycache__"))
        self.addCleanup(self.folder.cleanup)

    def edit(self, path, old, new):
        file = self.root / path
        text = file.read_text("utf-8")
        self.assertIn(old, text)
        file.write_text(text.replace(old, new, 1), "utf-8")

    def assertProblem(self, words):
        problems = check.check(self.root)
        self.assertTrue(any(words in p for p in problems), problems)

    def test_current_repository_passes(self):
        self.assertEqual(check.check(self.root), [])

    def test_version_drift(self):
        path = self.root / PLUGIN / "plugin.json"
        data = json.loads(path.read_text("utf-8"))
        data["version"] = "0.0.1"
        path.write_text(json.dumps(data), "utf-8")
        self.assertProblem("version differs")

    def test_skill_name_mismatch(self):
        self.edit(f"{PLUGIN}/skills/brief-audit/SKILL.md", "name: brief-audit", "name: brief-review")
        self.assertProblem("frontmatter name")

    def test_unquoted_colon_in_description(self):
        self.edit(f"{PLUGIN}/skills/brief-audit/SKILL.md", "description: Find", "description: Audit: find")
        self.assertProblem("double quotes")

    def test_handoff_to_a_missing_skill(self):
        self.edit(f"{PLUGIN}/skills/brief-audit/SKILL.md", "use case-treatment-check", "use case-law-check")
        self.assertProblem("unknown skill case-law-check")

    def test_missing_reference(self):
        (self.root / PLUGIN / "skills/argument-review/references/reviewer-brief.md").unlink()
        self.assertProblem("linked file is missing")

    def test_broken_section_link(self):
        self.edit("docs/tools.html", 'id="overlap"', 'id="overlaps"')
        self.assertProblem("no such section")

    def test_broken_download(self):
        (self.root / "docs/files/matter-note.txt").unlink()
        self.assertProblem("files/matter-note.txt")

    def test_link_outside_the_published_folder(self):
        self.edit("docs/practice.html", 'href="./"', 'href="../README.md"')
        self.assertProblem("not published")

    def test_missing_markdown_heading(self):
        self.edit("LEGAL-TOOLS.md", "](#using-", "](#nope-")
        self.assertProblem("no such heading")

    def test_stray_system_file_is_ignored(self):
        (self.root / PLUGIN / "skills/.DS_Store").write_bytes(b"x")
        self.assertEqual(check.check(self.root), [])

    def test_unbalanced_html(self):
        self.edit("docs/practice.html", "</section>", "")
        self.assertProblem("practice.html")


class ReleaseZip(unittest.TestCase):
    def test_same_bytes_and_plugin_at_the_root(self):
        with tempfile.TemporaryDirectory() as folder:
            first, second = Path(folder, "a.zip"), Path(folder, "b.zip")
            build_zip.build(first)
            build_zip.build(second)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertEqual(build_zip.compare(first), [])
            with zipfile.ZipFile(first) as archive:
                self.assertIn("plugin.json", archive.namelist())
                self.assertIn(".codex-plugin/plugin.json", archive.namelist())


if __name__ == "__main__":
    unittest.main()
