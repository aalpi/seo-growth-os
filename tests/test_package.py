"""Packaging checks for the public repository: plugin manifests, versions, license and installer."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "seo-growth-os"
PLUGIN_DIR = ROOT / ".claude-plugin"
INSTALLER = ROOT / "tools" / "install.py"


def skill_version() -> str:
    match = re.search(r'^\s+version:\s*"([^"]+)"', (SKILL / "SKILL.md").read_text(encoding="utf-8"), re.M)
    return match.group(1) if match else ""


def run_installer(*args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", str(INSTALLER), *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=env, timeout=120)


@unittest.skipUnless((PLUGIN_DIR / "plugin.json").is_file(), "public repository layout only")
class PackageTests(unittest.TestCase):
    def test_plugin_manifest(self):
        plugin = json.loads((PLUGIN_DIR / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(plugin["name"], "seo-growth-os")
        self.assertEqual(plugin["version"], skill_version())
        roles = sorted(f"./skills/seo-growth-os/roles/{p.name}" for p in (SKILL / "roles").glob("*.md"))
        self.assertEqual(sorted(plugin["agents"]), roles)

    def test_marketplace_manifest(self):
        market = json.loads((PLUGIN_DIR / "marketplace.json").read_text(encoding="utf-8"))
        self.assertRegex(market["name"], r"^[a-z0-9][a-z0-9._-]*$")
        self.assertTrue(market["owner"]["name"])
        self.assertEqual([(p["name"], p["source"]) for p in market["plugins"]], [("seo-growth-os", "./")])

    def test_changelog_lists_current_version(self):
        self.assertIn(f"## {skill_version()} ", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))

    def test_license_ships_with_the_skill(self):
        text = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("MIT License"))
        self.assertEqual(text, (SKILL / "LICENSE.txt").read_text(encoding="utf-8"))

    def test_installer_round_trip(self):
        env = {k: v for k, v in os.environ.items() if k != "CODEX_HOME"}
        roles = sorted(p.name for p in (SKILL / "roles").glob("*.md"))
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)

            def install(*args: str) -> str:
                res = run_installer("--home", tmp, *args, env=env)
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                return res.stdout

            install("--dry-run")
            self.assertFalse((home / ".claude").exists())
            install()
            for skill_dir in (home / ".claude" / "skills" / "seo-growth-os",
                              home / ".codex" / "skills" / "seo-growth-os"):
                self.assertTrue((skill_dir / "SKILL.md").is_file())
                self.assertFalse(list(skill_dir.rglob("__pycache__")))
            self.assertEqual(sorted(p.name for p in (home / ".claude" / "agents").glob("*.md")), roles)
            self.assertIn("skip", install())
            self.assertIn("update", install("--force"))
            install("--uninstall")
            self.assertFalse((home / ".claude" / "skills" / "seo-growth-os").exists())
            self.assertFalse((home / ".codex" / "skills" / "seo-growth-os").exists())
            self.assertEqual(list((home / ".claude" / "agents").glob("*.md")), [])

    def test_project_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "site"
            res = run_installer("--home", tmp, "--project", str(project))
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertTrue((project / ".claude" / "skills" / "seo-growth-os" / "SKILL.md").is_file())
            self.assertTrue((project / ".agents" / "skills" / "seo-growth-os" / "SKILL.md").is_file())
            self.assertTrue((project / ".claude" / "agents" / "seo-quality-reviewer.md").is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
