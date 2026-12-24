"""Checks that the plugin files for Claude Code and Codex agree and point at the skill."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Plugin(unittest.TestCase):
    def read(self, name):
        return json.loads((ROOT / name).read_text())

    def test_versions_match(self):
        self.assertEqual(self.read(".claude-plugin/plugin.json")["version"], self.read(".codex-plugin/plugin.json")["version"])

    def test_skill_is_where_the_plugins_say(self):
        folders = [*self.read(".claude-plugin/plugin.json")["skills"], self.read(".codex-plugin/plugin.json")["skills"]]
        for folder in folders:
            self.assertTrue((ROOT / folder / "agentlint" / "SKILL.md").is_file(), folder)


if __name__ == "__main__":
    unittest.main()
