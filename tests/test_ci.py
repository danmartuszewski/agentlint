"""Tests for the CI linter. They call no model."""

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "ci"), str(ROOT / "tests")]
import agentlint  # noqa: E402
import run  # noqa: E402


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()

    def lint(self, files, links=()):
        for name, text in files.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text)
        for name, target in links:
            (self.root / name).symlink_to(target)
        run.git(self.root, "init", "--quiet")
        return [(level, name, line) for level, name, line, _ in agentlint.lint(self.root)[1]]


class Loading(Case):
    def test_hidden_from_claude(self):
        self.assertEqual(self.lint({"AGENTS.md": "Use uv.", "CLAUDE.md": "Use tabs."}), [("warning", "AGENTS.md", 1)])

    def test_not_hidden(self):
        for claude in ("@AGENTS.md\n", "Use uv. Use tabs.", "Follow `AGENTS.md`."):
            with self.subTest(claude):
                self.assertEqual(self.lint({"AGENTS.md": "Use uv.", "CLAUDE.md": claude}), [])

    def test_import_through_another_file_and_symlink(self):
        self.assertEqual(self.lint({"AGENTS.md": "Use uv.", "CLAUDE.md": "@docs/a.md", "docs/a.md": "@../AGENTS.md"}), [])

    def test_symlink(self):
        self.assertEqual(self.lint({"AGENTS.md": "Use uv."}, [("CLAUDE.md", "AGENTS.md")]), [])

    def test_override(self):
        self.assertEqual(self.lint({"a/AGENTS.md": "Use uv.", "a/AGENTS.override.md": "Use tabs."}), [("error", "a/AGENTS.md", 1)])

    def test_codex_size_adds_up_along_a_path_only(self):
        big = "x" * 20_000
        self.assertEqual(self.lint({"AGENTS.md": big, "a/README": "", "b/AGENTS.md": big, "b/c/AGENTS.md": "y"}), [("error", "b/AGENTS.md", 1)])
        self.setUp()
        self.assertEqual(self.lint({"a/AGENTS.md": big, "b/AGENTS.md": big}), [])

    def test_rule_folders(self):
        found = self.lint({
            ".cursor/rules/a.md": "x", ".cursor/rules/b.mdc": "---\nalwaysApply: false\n---\nx",
            ".cursor/rules/c.mdc": "---\nglobs: src/**\nalwaysApply: false\n---\nx",
            ".github/instructions/d.md": "x", ".github/instructions/e.instructions.md": "x",
            ".agents/rules/f.md": "x", ".agents/rules/g.md": "---\ntrigger: always_on\n---\nx"})
        self.assertEqual(found, [("error", ".agents/rules/f.md", 1), ("error", ".cursor/rules/a.md", 1),
                                 ("error", ".github/instructions/d.md", 1), ("warning", ".cursor/rules/b.mdc", 1)])


    def test_broken_link(self):
        self.assertEqual(self.lint({"a.md": "x"}, [("CLAUDE.md", "docs/gone.md")]), [("error", "CLAUDE.md", 1)])

    def test_advice_for_claude_folder_can_be_followed(self):
        self.lint({"AGENTS.md": "Use uv.", ".claude/CLAUDE.md": "Use tabs."})
        self.assertIn("Add @../AGENTS.md there", agentlint.lint(self.root)[1][0][3])
        self.assertEqual(self.lint({".claude/CLAUDE.md": "Use tabs.\n@../AGENTS.md\n"}), [])

    def test_frontmatter_forms(self):
        self.assertEqual(self.lint({
            ".cursor/rules/a.mdc": "---\nglobs:\n  - src/**\n---\nx", ".cursor/rules/b.mdc": "---\ndescription:\n  Use it\n---\nx",
            ".cursor/rules/c.mdc": "\ufeff---\nalwaysApply: true # always\n---\nx",
            ".cursor/rules/d.mdc": "---\nglobs:\n- src/**\n---\nx",
            ".agents/rules/e.md": "---\ntrigger: 'always_on' # x\n---\nx"}), [])

    def test_links_out_of_the_repository_are_not_read(self):
        with tempfile.TemporaryDirectory() as other:
            (Path(other) / "x.md").write_text("ghp_" + "a1B2" * 10)
            os.mkfifo(Path(other) / "pipe")
            self.assertEqual(self.lint({}, [("AGENTS.md", f"{other}/x.md"), ("CLAUDE.md", f"{other}/pipe")]), [])


class Truth(Case):
    def test_missing_path_script_and_import(self):
        package = json.dumps({"scripts": {"test": "x"}})
        found = self.lint({"package.json": package, "CLAUDE.md": "`src/a.ts`\n`npm run test`\n`npm run lint`\n@docs/no.md\n"})
        self.assertEqual(found, [("error", "CLAUDE.md", 3), ("error", "CLAUDE.md", 4)])
        self.assertEqual(self.lint({"src/b.ts": "", "CLAUDE.md": "`src/a.ts`"}), [("warning", "CLAUDE.md", 1)])

    def test_text_that_only_looks_like_an_import_or_script(self):
        lines = ["Use @pytest.fixture", "Only @acme.com addresses", "Ask @jane.doe", "@../shared/rules.md", "`../other/docs/a.md`",
                 "`bun run server.ts`", "`yarn run eslint`", "`npm run -s test`", "`npm run test:<name>`", "`npm run test:*`",
                 "```npm run test```", "then npm run speed", "~~~", "@docs/none.md", "first npm run test.", "~~~", "`vercel/next.js`", "`docs.acme.com/guide/index.html`"]
        self.assertEqual(self.lint({"package.json": json.dumps({"scripts": {"test": "x"}}), "CLAUDE.md": "\n".join(lines)}), [])

    def test_quiet_about_what_it_cannot_know(self):
        lines = ["`https://a.example/b/c.md`", "`src/**/*.ts`", "`migrations/<name>.sql`", "`$HOME/a/b.md`", "`~/a/b.md`",
                 "`/etc/a/b.conf`", "`docs/x.md` is planned", "`dist/app.js` is generated", "`path/to/file.ts`", "`@scope/pkg.js`",
                 "KB: `/srv/kb/` (`docs/server.md`)", "`application/json`", "`gateway.example/docs/v2.html`", "mail a@b.com", "`c.ts`"]
        self.assertEqual(self.lint({"CLAUDE.md": "\n".join(lines)}), [])

    def test_ignored_by_git(self):
        self.assertEqual(self.lint({".gitignore": "/local/\n", "CLAUDE.md": "`local/settings.json`"}), [])
        self.assertEqual(self.lint({".gitignore": "CLAUDE.local.md", "CLAUDE.md": "@CLAUDE.local.md"}), [])
        self.assertEqual(self.lint({"a/.gitignore": "x/", "a/CLAUDE.md": "`x/settings.json`"}), [])

    def test_relative_to_a_nested_file(self):
        self.assertEqual(self.lint({"a/src/x.py": "", "a/AGENTS.md": "`src/x.py`", "AGENTS.md": "`src/x.py`"}), [])

    def test_history_makes_it_an_error(self):
        self.lint({"a/src/żółw.py": "a = 1\nb = 2\n", "a/CLAUDE.md": "`src/żółw.py`"})
        run.git(self.root, "add", "--all")
        run.git(self.root, "commit", "-qm", "a")
        run.git(self.root, "mv", "a/src/żółw.py", "a/src/new.py")
        run.git(self.root, "commit", "-qm", "b")
        for root in (self.root, self.root / "a"):
            level, _, _, message = agentlint.lint(root)[1][0]
            self.assertEqual(level, "error")
            self.assertIn("src/new.py", message)

    def test_works_without_git(self):
        with mock.patch.object(agentlint.subprocess, "run", side_effect=FileNotFoundError):
            files = {"src/b.ts": "", "CLAUDE.md": "`src/a.ts`"}
            for name, text in files.items():
                (self.root / name).parent.mkdir(exist_ok=True)
                (self.root / name).write_text(text)
            self.assertEqual(len(agentlint.lint(self.root)[1]), 1)


class Output(Case):
    def main(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = agentlint.main([str(self.root), *args])
        return code, out.getvalue()

    def test_secret_is_reported_and_never_printed(self):
        secret = "ghp_" + "a1B2" * 10
        self.assertEqual(self.lint({"CLAUDE.md": f"token {secret}"}), [("error", "CLAUDE.md", 1)])
        for form in ("text", "github"):
            code, out = self.main("--format", form)
            self.assertEqual(code, 1)
            self.assertNotIn(secret[:12], out)

    def test_secret_inside_another_message(self):
        secret = "ghp_" + "a1B2" * 10
        self.lint({"package.json": '{"scripts": {"a": "b"}}', "keys/x": "",
                   "CLAUDE.md": f"`keys/{secret}.pem`\n`npm run deploy:{secret}`\n@keys/{secret}.md\n"})
        code, out = self.main("--format", "text")
        self.assertEqual(out.count("[secret]"), 3)
        self.assertNotIn(secret[:12], out)

    def test_placeholders_are_not_secrets(self):
        self.assertEqual(self.lint({"CLAUDE.md": "xoxb-your-token-here AKIAIOSFODNN7EXAMPLE sk-" + "x" * 40}), [])

    def test_exit_codes_and_ignore(self):
        self.lint({"AGENTS.md": "Use uv.", "CLAUDE.md": "Use tabs."})
        self.assertEqual(self.main()[0], 0)
        self.assertEqual(self.main("--strict")[0], 1)
        self.assertEqual(self.main("--strict", "--ignore", "Claude Code skips")[0], 0)

    def test_annotations_start_at_the_workspace(self):
        with mock.patch.dict(os.environ, {"GITHUB_WORKSPACE": str(self.root)}):
            self.assertEqual(agentlint.annotated(self.root / "pkg", "CLAUDE.md"), "pkg/CLAUDE.md")

    def test_github_format_escapes(self):
        self.assertEqual(agentlint.escape("a:b,c%\n", ":,"), "a%3Ab%2Cc%25%0A")


class Samples(Case):
    """The clean samples stay silent, and the problems a script can find are found."""

    def test_samples(self):
        expected = {
            "copilot-dotnet": [("error", ".github/instructions/testing.md", 1)],
            "cursor-rules": [("error", ".cursor/rules/api-errors.md", 1)],
            "node-dead-refs": [("error", "CLAUDE.md", 6), ("warning", "CLAUDE.md", 11)],
            "python-drift": [("warning", "AGENTS.md", 1)],
            "shadowed-agents": [("error", "payments/AGENTS.md", 1), ("warning", "AGENTS.md", 1)],
        }
        for fixture in sorted(run.FIXTURES.iterdir()):
            with self.subTest(fixture.name), tempfile.TemporaryDirectory() as folder:
                self.root = Path(folder).resolve() / "repo"
                shutil.copytree(fixture / "repo", self.root, symlinks=True)
                self.assertEqual(self.lint({}), expected.get(fixture.name, []))


if __name__ == "__main__":
    unittest.main()
