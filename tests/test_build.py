"""Build with the installed plugin entry point in isolated projects."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mkdocs.exceptions import PluginError

from mkdocs_packready import PackReadyPlugin, describe


class Builds(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.docs = self.root / "docs"
        self.docs.mkdir()
        (self.docs / "index.md").write_text("# Home\n[Web](https://example.invalid)\n")
        self.css = self.docs / "custom.css"
        self.css.write_text("body { background: url('assets/texture.png'); }")

    def build(self, options="fail_on: missing", ok=True):
        (self.root / "mkdocs.yml").write_text(
            "site_name: Test\nsite_dir: output\nextra_css: [custom.css]\n"
            f"plugins:\n  - search\n  - packready:\n      {options}\n"
        )
        result = subprocess.run(
            [sys.executable, "-m", "mkdocs", "build", "--strict"],
            cwd=self.root,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=60,
            check=False,
        )
        self.assertEqual(result.returncode == 0, ok, result.stdout)
        return result.stdout

    def test_missing_css_asset_then_repair(self):
        output = self.build("max_findings: 1", ok=False)
        self.assertIn("custom.css:1", output)
        self.assertIn("assets/texture.png", output)
        (self.docs / "assets").mkdir()
        (self.docs / "assets/texture.png").write_bytes(b"fixture")
        self.assertIn("0 failing policy", self.build())
        self.assertTrue((self.root / "output/search/search_index.json").exists())

    def test_report_only(self):
        self.assertIn("assets/texture.png", self.build("fail_on: never"))

    def test_remote_asset(self):
        self.css.write_text(
            "body { background: url(https://example.invalid/logo.png); }"
        )
        self.assertIn("example.invalid", self.build())
        self.assertIn(
            "failed the blockers policy", self.build("fail_on: blockers", ok=False)
        )

    def test_invalid_limit(self):
        self.assertIn(
            "max_findings must be positive", self.build("max_findings: 0", ok=False)
        )

    def test_incomplete_scan(self):
        plugin = PackReadyPlugin()
        plugin.load_config({})
        report = {"summary": {"sources": 1}, "coverage": {"limit_reached": True}}
        with (
            patch("mkdocs_packready.scan", return_value=report),
            self.assertRaisesRegex(PluginError, "incomplete"),
        ):
            plugin.on_post_build(config=type("Site", (), {"site_dir": "output"})())

    def test_single_line_diagnostic(self):
        item = {"title": "Missing", "target": "a\nb", "sources": [{"file": "x\ry"}]}
        self.assertEqual(describe(item), "x?y - Missing: a?b")
