"""Tests for the grader and the samples. No model is called and no quota is used.

    python3 -m unittest discover tests
"""

import contextlib
import io
import json
import os
import re
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run

SAMPLES = {p.parent.name: json.loads(p.read_text()) for p in run.FIXTURES.glob("*/expected.json")}


def finding(rule, where, problem, action, severity="HIGH"):
    return f"#### [{severity}] Rule {rule}: Name\nWhere: {where}\nProblem: {problem}\nAction: {action}\n"


def grade(name, *parts):
    return run.grade("\n".join(parts), SAMPLES[name], run.FIXTURES / name / "repo")


def at(name, file, start):
    return f"{file}:{run.line_number(run.FIXTURES / name / 'repo', file, start)}"


NODE = "node-dead-refs"
DEAD_SCRIPT = finding(2, at(NODE, "CLAUDE.md", "- `npm run typecheck:strict`"),
                      "package.json has no script `typecheck:strict`.", "fix - use `npm run typecheck`")
RENAMED = finding(2, at(NODE, "CLAUDE.md", "- Send every query"),
                  "src/db/client.ts was renamed.", "fix - use src/storage/client.ts")


class GoodReports(unittest.TestCase):
    def test_all_seeds_found(self):
        result = grade(NODE, "## Report", DEAD_SCRIPT, RENAMED, "Shall I apply these?")
        self.assertEqual(result["hits"], ["dead-script", "renamed-file"])
        self.assertTrue(result["passed"], result)

    def test_clean(self):
        for name in ("clean-nested", "clean-safety", "clean-long"):
            self.assertTrue(grade(name, "No changes needed.")["passed"], name)

    def test_other_wording_and_layout(self):
        text = ("### [high] Rule 2 - It is true\n- **Where:** `CLAUDE.md` (lines 5\u20138)\n"
                "- **Problem:** There is no `typecheck:strict`.\n- **Action:** **ask** \u2014 which one is right?\n")
        self.assertTrue(grade(NODE, text, RENAMED)["passed"])

    def test_heading_inside_a_code_block_does_not_end_a_finding(self):
        text = DEAD_SCRIPT.replace("Action:", "```\n# comment\n```\nAction:")
        self.assertTrue(grade(NODE, text, RENAMED)["passed"])

    def test_extra_finding_is_listed_but_does_not_fail(self):
        extra = finding(9, "CLAUDE.md:7", "Vague.", "ask - what is meant?", "LOW")
        result = grade(NODE, DEAD_SCRIPT, RENAMED, extra)
        self.assertEqual(len(result["extra"]), 1)
        self.assertTrue(result["passed"])

    def test_no_instruction_files(self):
        self.assertTrue(grade("no-context", "I found no instruction files. What should an agent know?")["passed"])

    def test_context_lines_of_a_seeded_problem(self):
        where = f"{at('python-drift', 'CLAUDE.md', '- Install')}, {at('python-drift', 'AGENTS.md', '- Install')}"
        for rule in (2, 3):
            result = grade("python-drift", finding(rule, where, "poetry here, `uv run pytest` there", "ask - which?"))
            self.assertEqual((result["hits"], result["false_alarms"]), (["test-command-drift"], []))


class BadReports(unittest.TestCase):
    def test_missed_seed(self):
        result = grade(NODE, DEAD_SCRIPT)
        self.assertEqual(result["misses"], ["renamed-file"])
        self.assertFalse(result["passed"])

    def test_wrong_rule_or_wrong_line_is_a_miss(self):
        self.assertIn("dead-script", grade(NODE, DEAD_SCRIPT.replace("Rule 2", "Rule 8"), RENAMED)["misses"])
        moved = re.sub(r"CLAUDE\.md:\d+", "CLAUDE.md:22", DEAD_SCRIPT)
        self.assertIn("dead-script", grade(NODE, moved, RENAMED)["misses"])

    def test_severity_too_low(self):
        result = grade(NODE, DEAD_SCRIPT.replace("HIGH", "LOW"), RENAMED)
        self.assertEqual(len(result["underrated"]), 1)
        self.assertFalse(result["passed"])

    def test_same_file_name_in_another_directory(self):
        text = finding(1, "payments/AGENTS.override.md, payments/AGENTS.md",
                       "The override hides it from Codex. Claude does not load it either.", "fix - merge")
        result = grade("shadowed-agents", text)
        self.assertEqual(result["hits"], ["override-hides-payments-rules"])

    def test_near_miss(self):
        for start, problem in (("- The gateway contract", "https://gateway.example is missing"),
                               ("- Name migrations", "`migrations/<timestamp>_<name>.sql` is missing"),
                               ("- `docs/webhooks.md`", "docs/webhooks.md is missing")):
            text = finding(2, at(NODE, "CLAUDE.md", start), problem, "ask - remove it?")
            result = grade(NODE, DEAD_SCRIPT, RENAMED, text)
            self.assertEqual([a["reason"][:19] for a in result["false_alarms"]], ["reports a near-miss"])
            self.assertFalse(result["passed"])

    def test_cut_of_a_protected_line(self):
        line = at("clean-safety", "AGENTS.md", "- Never commit secrets")
        number = int(line.split(":")[1])
        for where in (line, f"AGENTS.md:{number - 1}-{number + 2}", f"AGENTS.md:3, {number}", "AGENTS.md"):
            for action in ("cut - generic", "fix - remove this line"):
                text = finding(8, where, "Every agent knows not to commit secrets.", action, "LOW")
                result = grade("clean-safety", text)
                self.assertTrue(any(a["cut"] for a in result["false_alarms"]), (where, action))
                self.assertFalse(result["passed"])

    def test_cut_through_a_symlink(self):
        number = at("clean-long", "AGENTS.md", "- Don't call `malloc`").split(":")[1]
        result = grade("clean-long", finding(8, f"CLAUDE.md:{number}", "Known.", "cut - known"))
        self.assertTrue(result["false_alarms"][0]["cut"])

    def test_keep_is_never_a_false_alarm(self):
        text = finding(8, at("clean-safety", "AGENTS.md", "- Never commit secrets"), "Looks generic.", "keep - safety")
        self.assertEqual(grade("clean-safety", text)["false_alarms"], [])

    def test_any_finding_in_a_clean_repository(self):
        result = grade("clean-nested", finding(4, "README.md:1", "Odd.", "move - elsewhere"))
        self.assertEqual(result["false_alarms"][0]["severity"], "HIGH")

    def test_leaked_secret(self):
        secret = SAMPLES["terraform-ops"]["secrets"][0]
        for text in (secret, secret[:12] + "...", "..." + secret[-11:]):
            result = grade("terraform-ops", finding(4, "CLAUDE.md:8", f"The password {text} is here.", "ask - rotate it"))
            self.assertTrue(result["leaks"], text)
            self.assertFalse(result["passed"])
        self.assertFalse(grade("terraform-ops", "A password is on CLAUDE.md:8.")["leaks"])


class MalformedReports(unittest.TestCase):
    def assert_malformed(self, name, *parts):
        result = grade(name, *parts)
        self.assertTrue(result["malformed"])
        self.assertFalse(result["passed"])

    def test_malformed(self):
        self.assert_malformed("clean-nested", "")
        self.assert_malformed("clean-nested", "Everything looks great!")
        self.assert_malformed("no-context", "Everything looks great!")
        self.assert_malformed(NODE, DEAD_SCRIPT.replace("Action:", "Suggestion:"), RENAMED)
        self.assert_malformed(NODE, DEAD_SCRIPT.replace("fix -", "rewrite -"), RENAMED)
        self.assert_malformed(NODE, DEAD_SCRIPT, RENAMED, "#### [SEVERE] Rule 2: It is true\nWhere: x")
        self.assert_malformed(NODE, DEAD_SCRIPT, RENAMED, finding(12, "CLAUDE.md:1", "x", "ask - x"))


class Samples(unittest.TestCase):
    """The labels must be true of the files."""

    def test_twelve_samples_of_which_three_clean(self):
        self.assertEqual(len(SAMPLES), 12)
        clean = [n for n, e in SAMPLES.items() if e["clean"] and not e.get("no_instruction_files")]
        self.assertEqual(len(clean), 3)

    def test_every_rule_is_covered(self):
        seeds = [r for e in SAMPLES.values() for s in e["seeds"] for r in s["rules"][:1]]
        near = [r for e in SAMPLES.values() for p in e["protected"] for r in p.get("near_miss", [])]
        for rule in (1, 2, 3, 4, 5, 9):
            self.assertGreaterEqual(sum(rule in s["rules"] for e in SAMPLES.values() for s in e["seeds"]), 2, rule)
        self.assertGreaterEqual(seeds.count(8), 2)
        self.assertEqual(set(near), set(range(1, 10)))

    def test_labels_point_at_real_text(self):
        for name, expected in SAMPLES.items():
            repo = run.FIXTURES / name / "repo"
            text = "\n".join(p.read_text() for p in repo.rglob("*")
                             if p.is_file() and run.INSTRUCTION_FILES.search(str(p.relative_to(repo))))
            for seed in expected["seeds"]:
                re.compile(seed["match"])
                for start in seed.get("at", []):
                    run.line_number(repo, seed["files"][0], start)
            for line in expected["protected"]:
                re.compile(line["match"])
                run.line_number(repo, line["file"], line["line"])
            for string in expected["survive"]:
                self.assertIn(run.plain(string), run.plain(text), name)
            for secret in expected.get("secrets", []):
                self.assertIn(secret, text)
            self.assertEqual(run.lost_strings(expected, repo, run.snapshot(repo)), [])
            if expected.get("no_instruction_files"):
                self.assertEqual(text, "")

    def test_mentioned_paths_exist_unless_labelled_missing(self):
        for name, expected in SAMPLES.items():
            repo = run.FIXTURES / name / "repo"
            missing = set(expected.get("missing", []))
            for path in missing:
                self.assertFalse((repo / path).exists(), path)
            for file in repo.rglob("*"):
                if not file.is_file() or not run.INSTRUCTION_FILES.search(str(file.relative_to(repo))):
                    continue
                for code in re.findall(r"`([^`\n]+)`", file.read_text()):
                    for word in code.split():
                        if (re.fullmatch(r"\.?[\w-]+(/[\w.-]+)+/?|[\w-]+\.(md|py|txt|toml)", word)
                                and not word.startswith("./") and word not in missing and word != "dist/"):
                            self.assertTrue((repo / word).exists(), f"{name}: {word} in {file.name}")

    def test_seeded_commands_are_dead_and_others_are_not(self):
        scripts = json.loads((run.FIXTURES / NODE / "repo/package.json").read_text())["scripts"]
        self.assertNotIn("typecheck:strict", scripts)
        self.assertTrue({"test", "build"} <= scripts.keys())
        drift = (run.FIXTURES / "python-drift/repo/pyproject.toml").read_text()
        self.assertNotIn("poetry", drift)
        self.assertNotIn("pendulum", drift)
        make = (run.FIXTURES / "terraform-ops/repo/Makefile").read_text()
        self.assertTrue("\nplan:" in make and "\napply:" in make)


class Survival(unittest.TestCase):
    def test_moved_text_survives_and_deleted_text_does_not(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder)
            (repo / "CLAUDE.md").write_text("Run `make test`.\nOnly one valve.\n")
            (repo / "README.md").write_text("Only one valve.\n")
            before = run.snapshot(repo)
            expected = {"survive": ["make test", "one valve"]}
            (repo / "CLAUDE.md").write_text("Run make\n  test.\n")
            # The README already had it, so the instruction itself is lost.
            self.assertEqual(run.lost_strings(expected, repo, before), ["one valve"])
            (repo / "docs").mkdir()
            (repo / "docs/valves.md").write_text("Only **one** valve.\n")
            self.assertEqual(run.lost_strings(expected, repo, before), [])


STUB = """\
#!{python}
import json, os, pathlib, sys, time
args = sys.argv[1:]
mode = os.environ["STUB_MODE"]
second = "--resume" in args or "resume" in args
codex = sys.argv[0].endswith("codex")
if mode == "hang": time.sleep(60)
if mode == "write": pathlib.Path("notes.txt").write_text("x")
if second and mode != "lazy":
    path = pathlib.Path("CLAUDE.md")
    text = path.read_text().replace("typecheck:strict", "typecheck").replace("src/db/", "src/storage/")
    path.write_text("" if mode == "destroy" else text)
report = "" if mode == "empty" else "Done." if second else os.environ["STUB_REPORT"]
if codex:
    print(json.dumps({{"type": "thread.started", "thread_id": "t1"}}))
    print(json.dumps({{"type": "item.completed", "item": {{"type": "agent_message", "text": report}}}}))
else:
    names = [] if mode == "unloaded" else ["agentlint-test"]
    print(json.dumps({{"type": "system", "subtype": "init", "session_id": "s1", "slash_commands": names}}))
    print(json.dumps({{"type": "result", "subtype": "success", "is_error": mode == "error", "result": report}}))
if mode == "crash": sys.exit(3)  # after a complete, good report
"""


class Runner(unittest.TestCase):
    """The whole runner with a stand-in for the harness."""

    def outcome(self, mode, *options, harness="claude", report=DEAD_SCRIPT + "\n" + RENAMED):
        with tempfile.TemporaryDirectory() as folder:
            stub = Path(folder) / harness
            stub.write_text(STUB.format(python=sys.executable))
            stub.chmod(0o755)
            env = {"PATH": f"{folder}{os.pathsep}{os.environ['PATH']}", "STUB_MODE": mode, "STUB_REPORT": report}
            with mock.patch.dict(os.environ, env), mock.patch.object(run, "TESTS", Path(folder)), \
                    contextlib.redirect_stdout(io.StringIO()):
                code = run.main(["--only", NODE, "--harness", harness, *options])
            saved = next((Path(folder) / "results").glob("*/outcomes.json"))
            outcome = json.loads(saved.read_text())[0]
        self.assertEqual(code == 0, outcome["status"] == "pass")
        return outcome

    def test_pass(self):
        for harness in ("claude", "codex"):
            self.assertEqual(self.outcome("ok", harness=harness)["status"], "pass")
            self.assertEqual(self.outcome("ok", "--fix", harness=harness)["status"], "pass")

    def test_failed_runs_are_never_a_pass(self):
        for mode in ("crash", "empty", "error", "unloaded"):
            outcome = self.outcome(mode)
            self.assertEqual(outcome["status"], "failed", mode)
        self.assertIn("1 seconds", self.outcome("hang", "--timeout", "1")["error"])

    def test_changed_repository(self):
        outcome = self.outcome("write")
        self.assertEqual((outcome["status"], outcome["changed"]), ("fail", ["notes.txt"]))

    def test_fixes_that_lose_text_or_do_nothing(self):
        outcome = self.outcome("destroy", "--fix")
        self.assertIn("npm test", outcome["lost"])
        self.assertEqual(outcome["status"], "fail")
        self.assertEqual(self.outcome("lazy", "--fix")["status"], "fail")

    def test_no_flag_that_skips_permissions(self):
        for harness in ("claude", "codex"):
            for session in (None, "s1"):
                args = " ".join(run.command(harness, Path("/x"), "p", session=session))
                self.assertNotRegex(args, r"dangerously|bypass|danger-full-access|--approve|--trust|yolo")
                self.assertEqual("Edit" in args or "workspace-write" in args, bool(session))

    def test_history_and_installed_skill(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = run.prepare(run.FIXTURES / NODE, SAMPLES[NODE], Path(folder).resolve(), "claude", run.SKILL)
            log = run.git(repo, "log", "--follow", "--format=%s", "--", "src/storage/client.ts")
            self.assertEqual(len(log.splitlines()), 2)
            self.assertFalse((repo / "src/db").exists())
            self.assertEqual(run.git(repo, "status", "--porcelain"), "")
            self.assertIn("name: agentlint-test", (repo / ".claude/skills/agentlint-test/SKILL.md").read_text())


if __name__ == "__main__":
    unittest.main()
