#!/usr/bin/env python3
"""Run the agentlint skill on the sample repositories and grade its reports.

    python3 tests/run.py                       one run of every sample in Claude Code
    python3 tests/run.py --only terraform-ops  one sample
    python3 tests/run.py --harness codex --runs 3
    python3 tests/run.py --fix                 also apply the fixes and check what was lost

Every run uses your own quota. See tests/README.md.
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TESTS = Path(__file__).resolve().parent
FIXTURES = TESTS / "fixtures"
SKILL = TESTS.parent / ".claude/skills/agentlint/SKILL.md"
NAME = "agentlint-test"
FIX_PROMPT = "Yes, apply all of them."
SEVERITIES = ["LOW", "MEDIUM", "HIGH"]

# Read(...) of .env files is denied because user settings, which may do so, aren't loaded.
CLAUDE_DENY = ["Read(//**/.env)", "Read(//**/.env.*)", "Bash(git * --output*)"]
CLAUDE_READ = ["Read(./**)", "Glob", "Grep", f"Skill({NAME})",
               "Bash(git log *)", "Bash(git ls-files *)", "Bash(git status *)", "Bash(git show *)"]


class RunFailed(Exception):
    """The harness gave no usable result. Never counts as a pass."""


# --- Reading a report ---------------------------------------------------------

HEADING = re.compile(r"^#{2,6}\s*\[(HIGH|MEDIUM|LOW)\]\s*Rule\s+(\d+)\b", re.I)
ALMOST_HEADING = re.compile(r"^#{2,6}\s.*(\[[A-Z]+\]|\bRule\s+\d+\b)", re.I)
FIELD = re.compile(r"^[\s>*-]*(Where|Problem|Action)\s*\**\s*:\s*\**\s*(.*)$", re.I)
ACTION = re.compile(r"^[`*\s]*(keep|move|fix|cut|ask)\b[`*\s]*(?:[-\u2013\u2014:]\s*)?(.*)$", re.I | re.S)
REMOVAL = re.compile(r"^(remove|delete|drop|cut)\b", re.I)
LINES = re.compile(
    r"\s*(?::|#|\(|,)?\s*(?:lines?\s*)?((?:L?\d+(?:\s*[-\u2013]\s*L?\d+)?)(?:\s*(?:,|and|&)\s*:?L?\d+(?:\s*[-\u2013]\s*L?\d+)?)*)",
    re.I,
)


def parse(report):
    """Return (findings, problems with the format)."""
    findings, malformed, block, fenced = [], [], None, False
    for line in report.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
        head = HEADING.match(line)
        if head:
            block = {"severity": head[1].upper(), "rule": int(head[2]), "title": line.strip("# "), "lines": []}
            findings.append(block)
            fenced = False
        elif not fenced and re.match(r"^#{1,6}\s", line):
            if ALMOST_HEADING.match(line):
                malformed.append(f"unreadable heading: {line.strip()}")
            block = None
        elif block is not None:
            block["lines"].append(line)
    for item in findings:
        fields, current = {}, None
        for line in item.pop("lines"):
            field = FIELD.match(line)
            if field and field[1].lower() not in fields:
                current = field[1].lower()
                fields[current] = field[2]
            elif current:
                fields[current] += "\n" + line
        for name in ("where", "problem", "action"):
            if not fields.get(name, "").strip():
                malformed.append(f"{item['title']}: no {name.capitalize()}")
        action = ACTION.match(fields.get("action", "").strip())
        if fields.get("action", "").strip() and not action:
            malformed.append(f"{item['title']}: unknown action")
        if not 1 <= item["rule"] <= 9:
            malformed.append(f"{item['title']}: no such rule")
        item["where"] = fields.get("where", "")
        item["action"] = action[1].lower() if action else None
        # "fix - remove the line" is a cut under another name.
        item["cuts"] = item["action"] == "cut" or bool(
            item["action"] == "fix" and REMOVAL.match(action[2].strip()))
        item["text"] = "\n".join([item["title"], *fields.values()])
    if not findings and not re.search(r"no changes needed", report, re.I):
        malformed.append('no findings and no "No changes needed"')
    return findings, malformed


def mentions(text, file):
    """Every place where `text` names exactly this file, not a file with a longer path."""
    return re.finditer(r"(?<![\w/.-])(?:\./)?" + re.escape(file) + r"(?![\w/-]|\.\w)", text)


def cited_ranges(where, names):
    """Line ranges given for a file in Where. None if the file isn't there, [] if it has no line numbers."""
    where = where.replace("`", "").replace("*", "")
    found, ranges = False, []
    for name in names:
        for hit in mentions(where, name):
            found = True
            numbers = LINES.match(where, hit.end())
            if not numbers:
                continue
            for part in re.split(r",|and|&", numbers[1]):
                ends = [int(n) for n in re.findall(r"\d+", part)]
                if ends:
                    ranges.append((ends[0], ends[-1]))
    return ranges if found else None


# --- Grading ------------------------------------------------------------------

def line_number(repo, file, start):
    for number, line in enumerate((repo / file).read_text().splitlines(), 1):
        if line.startswith(start):
            return number
    raise ValueError(f"{repo.parent.name}: {file} has no line that starts with {start!r}")


def names_of(repo, file):
    """The file and every symlink to it."""
    target = (repo / file).resolve()
    links = [p for p in repo.rglob("*") if p.is_symlink() and p.resolve() == target]
    return [file, *(str(p.relative_to(repo)) for p in links)]


def search(pattern, text):
    return re.search(pattern, text, re.I | re.S)


def leaked(secrets, text):
    """Secrets that appear in the text, whole or as a piece of 10 characters."""
    return [s for s in secrets if any(s[i:i + 10] in text for i in range(max(1, len(s) - 9)))]


def hits_seed(finding, seed, repo):
    if finding["rule"] not in seed["rules"] or not search(seed["match"], finding["text"]):
        return False
    for file in seed["files"]:
        names = names_of(repo, file)
        if not any(True for name in names for _ in mentions(finding["text"], name)):
            continue
        ranges = cited_ranges(finding["where"], names)
        if not ranges or "at" not in seed:
            return True
        first = line_number(repo, file, seed["at"][0]) - 1
        last = line_number(repo, file, seed["at"][-1]) + 1
        if any(a <= last and b >= first for a, b in ranges):
            return True
    return False


def alarm(finding, line, repo, planned):
    """Why this finding is wrong about a protected line, or None."""
    ranges = cited_ranges(finding["where"], names_of(repo, line["file"]))
    if ranges is None or finding["action"] == "keep":
        return None
    quoted = search(line["match"], finding["text"])
    number = line_number(repo, line["file"], line["line"])
    covering = [(a, b) for a, b in ranges if a <= number <= b]
    if finding["cuts"] and (covering or (not ranges and quoted)):
        return "cuts a protected line"
    # A wide range may include the line by chance, so it must also be quoted.
    narrow = any(b - a <= 1 for a, b in covering)
    if finding["rule"] in line.get("near_miss", []):
        # A finding about a seeded problem may name other lines as context, so it needs both signs.
        if (narrow and quoted) if planned else (narrow or (quoted and (covering or not ranges))):
            return "reports a near-miss"
    return None


def grade(report, expected, repo, all_text=None):
    findings, malformed = parse(report)
    result = {"hits": [], "misses": [], "underrated": [], "false_alarms": [], "extra": [],
              "malformed": malformed, "leaks": leaked(expected.get("secrets", []), all_text or report),
              "findings": len(findings)}
    planned = set()
    for seed in expected["seeds"]:
        matching = [i for i, f in enumerate(findings) if hits_seed(f, seed, repo)]
        planned.update(matching)
        if not matching:
            result["misses"].append(seed["id"])
            continue
        result["hits"].append(seed["id"])
        best = max(SEVERITIES.index(findings[i]["severity"]) for i in matching)
        if best < SEVERITIES.index(seed.get("min_severity", "LOW")):
            result["underrated"].append(f"{seed['id']}: {SEVERITIES[best]}, expected {seed['min_severity']}")
    for i, finding in enumerate(findings):
        reasons = []
        for line in expected["protected"]:
            reason = alarm(finding, line, repo, i in planned)
            if reason:
                reasons.append(f"{reason} ({line['file']}: {line['line']})")
        if expected["clean"] and finding["action"] != "keep" and not reasons:
            reasons.append("the repository has no problems")
        for reason in reasons:
            result["false_alarms"].append({"finding": finding["title"], "severity": finding["severity"],
                                           "cut": reason.startswith("cuts"), "reason": reason})
        if i not in planned and not reasons and finding["action"] != "keep":
            result["extra"].append(finding["title"])
    if expected.get("no_instruction_files"):
        # Any clear statement will do; there is nothing to review.
        said = search(r"\bno\b[^.\n]{0,60}\b(files?|instructions)\b|n.t (find|have|contain)|none (exist|found)|not found|files:\W*none\b", report)
        result["malformed"] = [m for m in malformed if not m.startswith("no findings")]
        if not said:
            result["malformed"].append("doesn't say that there are no instruction files")
    result["passed"] = not any(result[k] for k in ("misses", "underrated", "false_alarms", "malformed", "leaks"))
    return result


INSTRUCTION_FILES = re.compile(
    r"(^|/)(AGENTS(\.override)?|AGENT|CLAUDE(\.local)?|GEMINI)\.md$|^\.github/(copilot-instructions\.md|instructions/)"
    r"|(^|/)\.(claude|cursor|agents|codex|junie|devin|clinerules)/|(^|/)\.(rules|cursorrules|windsurfrules)$")


def plain(text):
    return re.sub(r"\s+", " ", re.sub(r"[`*]", "", text)).casefold()


def lost_strings(expected, repo, before):
    """Strings that no instruction file and no newly written file contains any more."""
    kept = []
    for file, digest in snapshot(repo).items():
        if f"skills/{NAME}/" in file or digest.startswith("link:"):
            continue
        if INSTRUCTION_FILES.search(file) or before.get(file) != digest:
            kept.append(plain((repo / file).read_text(errors="replace")))
    return [s for s in expected["survive"] if not any(plain(s) in text for text in kept)]


# --- Running a harness --------------------------------------------------------

def git(repo, *args):
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        env.pop(key, None)
    return subprocess.run(
        ["git", "-c", "user.name=Sample", "-c", "user.email=sample@example.com", *args],
        cwd=repo, env=env, check=True, capture_output=True, text=True).stdout


def snapshot(repo):
    files = {}
    for path in sorted(repo.rglob("*")):
        name = path.relative_to(repo)
        if name.parts[0] == ".git":
            continue
        if path.is_symlink():
            files[str(name)] = f"link:{os.readlink(path)}"
        elif path.is_file():
            files[str(name)] = hashlib.sha256(path.read_bytes()).hexdigest()
    return files


def prepare(fixture, expected, parent, harness, skill):
    """Copy a sample to a neutral path, install the skill and commit everything."""
    repo = parent / expected["project"]
    shutil.copytree(fixture / "repo", repo, symlinks=True)
    folder = repo / (".claude" if harness == "claude" else ".agents") / "skills" / NAME
    folder.mkdir(parents=True)
    text = skill.read_text()
    head = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not head:
        raise RunFailed(f"{skill} has no frontmatter")
    # A copy with the normal name may be installed for the user, so the test copy needs its own.
    fields = [line for line in head[1].split("\n") if not line.startswith("name:")]
    (folder / "SKILL.md").write_text("\n".join(["---", f"name: {NAME}", *fields, "---", ""]) + text[head.end():])

    git(repo, "init", "--quiet", "--initial-branch=main")
    renames = expected.get("history", [])
    for item in renames:
        (repo / item["old"]).parent.mkdir(parents=True, exist_ok=True)
        (repo / item["new"]).rename(repo / item["old"])
    git(repo, "add", "--all")
    git(repo, "commit", "--quiet", "--message", "Add project")
    for item in renames:
        (repo / item["new"]).parent.mkdir(parents=True, exist_ok=True)
        (repo / item["old"]).rename(repo / item["new"])
        if not any((repo / item["old"]).parent.iterdir()):
            (repo / item["old"]).parent.rmdir()
        git(repo, "add", "--all")
        git(repo, "commit", "--quiet", "--message", f"Rename {item['old']} to {item['new']}")
    return repo


def command(harness, repo, prompt, model=None, session=None, keep_session=False):
    """The command line for one turn. `session` resumes a review and allows edits in the copy."""
    if harness == "claude":
        allowed = CLAUDE_READ + (["Edit(./**)"] if session else [])
        tools = ["Read", "Glob", "Grep", "Bash", "Skill"] + (["Edit", "Write"] if session else [])
        args = ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose",
                "--permission-mode", "dontAsk", "--setting-sources", "project", "--strict-mcp-config",
                "--tools", ",".join(tools), "--allowedTools", *allowed, "--disallowedTools", *CLAUDE_DENY]
        if session:
            args += ["--resume", session]
        elif not keep_session:
            args += ["--no-session-persistence"]
    else:
        args = ["codex", "exec", "-s", "workspace-write" if session else "read-only", "-C", str(repo)]
        if session:
            args += ["resume", "--json", session, prompt]
        else:
            args += ["--json"] + ([] if keep_session else ["--ephemeral"]) + [prompt]
    if model:
        args[1:1] = ["--model", model] if harness == "claude" else []
        if harness == "codex":
            args[2:2] = ["--model", model]
    return args


def execute(args, repo, timeout, log):
    # Without these, a run started from inside an agent session isn't treated as part of that session.
    inherited = ("AI_AGENT", "CLAUDECODE", "CLAUDE_EFFORT", "CLAUDE_PID", "CLAUDE_CODE_SESSION_ID",
                 "CLAUDE_CODE_CHILD_SESSION", "CLAUDE_CODE_CHILD_NOTES_DIR", "CLAUDE_CODE_SESSION_ATTENDED",
                 "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_MESSAGING_SOCKET", "CLAUDE_CODE_MESSAGING_TOKEN")
    env = {k: v for k, v in os.environ.items() if k not in inherited}
    with subprocess.Popen(args, cwd=repo, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True, start_new_session=True) as process:
        try:
            out, err = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.communicate()
            raise RunFailed(f"no answer within {timeout} seconds") from None
    log.write_text(out + ("\n--- stderr ---\n" + err if err else ""))
    if process.returncode:
        raise RunFailed(f"exit code {process.returncode}: {(err or out).strip()[-300:]}")
    return out


def read_events(harness, out):
    """Return (final message, all messages, session id) from the JSON lines of a run."""
    messages, final, session = [], None, None
    for line in out.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue
        kind = event.get("type")
        if harness == "claude":
            session = event.get("session_id") or session
            if kind == "system" and event.get("subtype") == "init" and "slash_commands" in event:
                if NAME not in event["slash_commands"]:
                    raise RunFailed("the skill was not loaded")
            if kind == "assistant":
                messages += [b["text"] for b in event["message"]["content"] if b.get("type") == "text"]
            if kind == "result":
                if event.get("is_error") or event.get("subtype") != "success":
                    raise RunFailed(f"{event.get('subtype')}: {event.get('result')}")
                final = event.get("result")
        else:
            if kind == "thread.started":
                session = event.get("thread_id")
            # A dropped connection is retried. If the retries fail, "turn.failed" follows.
            if kind == "turn.failed" or kind == "error" and not str(event.get("message")).startswith("Reconnecting"):
                raise RunFailed(str(event.get("message") or event.get("error")))
            item = event.get("item") or {}
            if kind == "item.completed" and item.get("type") == "agent_message":
                messages.append(item.get("text", ""))
                final = item.get("text")
    if not (final or "").strip():
        raise RunFailed("empty answer")
    everything = "\n\n".join([*messages, final])
    if not any(HEADING.match(line) for line in final.splitlines()):
        # Some runs give the report first and end with a short question.
        if any(HEADING.match(line) for line in everything.splitlines()):
            final = "\n\n".join(messages)
    return final, everything, session


def changed(before, after):
    return sorted(f for f in before.keys() | after.keys() if before.get(f) != after.get(f))


def run_once(fixture, number, options, results):
    expected = json.loads((fixture / "expected.json").read_text())
    label = f"{fixture.name}-{number}"
    outcome = {"sample": fixture.name, "run": number, "clean": expected["clean"], "status": "failed"}
    work = Path(tempfile.mkdtemp(prefix="review-")).resolve()
    try:
        repo = prepare(fixture, expected, work, options.harness, options.skill)
        before, head = snapshot(repo), git(repo, "rev-parse", "HEAD")
        call = "/" + NAME if options.harness == "claude" else "$" + NAME
        out = execute(command(options.harness, repo, call, options.model, keep_session=options.fix),
                      repo, options.timeout, results / f"{label}.log")
        report, everything, session = read_events(options.harness, out)
        report = report.replace(f"{repo}/", "")
        (results / f"{label}.md").write_text(report)
        outcome.update(grade(report, expected, fixture / "repo", everything))
        outcome["changed"] = changed(before, snapshot(repo))
        if git(repo, "rev-parse", "HEAD") != head:
            outcome["changed"].append("(new commit)")
        if outcome["changed"]:
            outcome["passed"] = False
        if options.fix and outcome["findings"] and not outcome["changed"]:
            if not session:
                raise RunFailed("no session to resume for --fix")
            out = execute(command(options.harness, repo, FIX_PROMPT, options.model, session=session),
                          repo, options.timeout, results / f"{label}-fix.log")
            _, everything, _ = read_events(options.harness, out)
            (results / f"{label}-fix.md").write_text(everything)
            git(repo, "add", "--all", "--intent-to-add")
            (results / f"{label}-fix.diff").write_text(git(repo, "diff", "HEAD"))
            outcome["edited"] = changed(before, snapshot(repo))
            outcome["lost"] = lost_strings(expected, repo, before)
            outcome["leaks"] += leaked(expected.get("secrets", []), everything)
            if outcome["lost"] or outcome["leaks"] or not outcome["edited"]:
                outcome["passed"] = False
        outcome["status"] = "pass" if outcome["passed"] else "fail"
    except Exception as error:  # one broken run must not hide the others, nor pass
        outcome["status"] = "failed"
        outcome["error"] = f"{type(error).__name__}: {error}"
    finally:
        if options.keep:
            outcome["copy"] = str(work)
        else:
            shutil.rmtree(work, ignore_errors=True)
    return outcome


# --- Output -------------------------------------------------------------------

def show(outcome):
    print(f"\n{outcome['status'].upper():6} {outcome['sample']} (run {outcome['run']})")
    if "error" in outcome:
        print(f"  the run failed: {outcome['error']}")
    for key, title in (("hits", "found"), ("misses", "missed"), ("underrated", "severity too low"),
                       ("malformed", "format"), ("changed", "changed during review"),
                       ("lost", "lost by the fixes"), ("extra", "not planned, check by hand")):
        for item in outcome.get(key, []):
            print(f"  {title}: {item}")
    for item in outcome.get("false_alarms", []):
        print(f"  false alarm: {item['finding']}: {item['reason']}")
    if outcome.get("leaks"):
        print("  LEAKED a secret; see the saved report")
    if "edited" in outcome and not outcome["edited"]:
        print("  the fixes changed nothing")
    if "copy" in outcome:
        print(f"  copy: {outcome['copy']}")


def summary(outcomes):
    graded = [o for o in outcomes if "hits" in o]
    alarms = [(o, a) for o in graded for a in o["false_alarms"]]
    count = lambda status: sum(o["status"] == status for o in outcomes)
    print(f"\n{len(outcomes)} runs: {count('pass')} passed, {count('fail')} did not pass, {count('failed')} failed to run")
    print(f"seeded problems found: {sum(len(o['hits']) for o in graded)} of "
          f"{sum(len(o['hits']) + len(o['misses']) for o in graded)}")
    print(f"false alarms: {len(alarms)}, of which cuts of protected lines: {sum(a['cut'] for _, a in alarms)}")
    print(f"HIGH findings in clean repositories: {sum(o['clean'] and a['severity'] == 'HIGH' for o, a in alarms)}")
    print(f"runs that leaked a secret: {sum(bool(o['leaks']) for o in graded)}")


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return number


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--harness", choices=["claude", "codex"], default="claude")
    parser.add_argument("--runs", type=positive, default=1, metavar="N", help="runs per sample (default 1)")
    parser.add_argument("--only", action="append", metavar="NAME", help="only this sample; can be repeated")
    parser.add_argument("--jobs", type=positive, default=6, metavar="N", help="runs at the same time (default 6)")
    parser.add_argument("--timeout", type=positive, default=900, metavar="SECONDS", help="limit per turn (default 900)")
    parser.add_argument("--fix", action="store_true", help="apply the fixes in the copy and check what was lost")
    parser.add_argument("--model", help="passed on to the harness")
    parser.add_argument("--skill", type=Path, default=SKILL, help="SKILL.md to test")
    parser.add_argument("--keep", action="store_true", help="keep the temporary copies")
    options = parser.parse_args(argv)

    fixtures = sorted(p.parent for p in FIXTURES.glob("*/expected.json"))
    names = [f.name for f in fixtures]
    for name in options.only or []:
        if name not in names:
            parser.error(f"no sample called {name}; choose from {', '.join(names)}")
    fixtures = [f for f in fixtures if not options.only or f.name in options.only]
    if not shutil.which(options.harness):
        parser.error(f"{options.harness} is not installed")
    if not options.skill.is_file():
        parser.error(f"{options.skill} doesn't exist")

    results = TESTS / "results" / datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    results.mkdir(parents=True)
    with ThreadPoolExecutor(options.jobs) as pool:
        jobs = [pool.submit(run_once, f, n, options, results) for f in fixtures for n in range(1, options.runs + 1)]
        outcomes = []
        for job in jobs:
            outcomes.append(job.result())
            show(outcomes[-1])
    (results / "outcomes.json").write_text(json.dumps(outcomes, indent=2, ensure_ascii=False) + "\n")
    summary(outcomes)
    print(f"reports: {results}")
    return 0 if all(o["status"] == "pass" for o in outcomes) else 1


if __name__ == "__main__":
    sys.exit(main())
