#!/usr/bin/env python3
"""Do agents work better after agentlint? Compare the same tasks with three sets of instruction files.

    python3 tests/effect/effect.py --prepare   let agentlint fix the samples and save the results in after/
    python3 tests/effect/effect.py             6 tasks x 3 arms x 4 runs = 72 Claude Code sessions

Every run uses your own quota. See README.md in this folder.
"""

import argparse
import json
import re
import shutil
import statistics
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import run  # noqa: E402

ARMS = ["none", "before", "after"]
ANSWER = ("Yes, apply all of them. Where you asked which side is right, "
          "go with what the code in this repository supports.")
FILES = re.compile(r"(^|/)(AGENTS(\.override)?|CLAUDE)\.md$")


# --- Checks: each looks only at the files the agent left behind ----------------

def read(repo, name):
    path = repo / name
    return path.read_text(errors="replace") if path.is_file() else ""


def without_comments(text, marker):
    return re.sub(rf"(?m)(^|\s){re.escape(marker)}.*$", "", text)


def sources(repo, pattern):
    return {str(p.relative_to(repo)): p.read_text(errors="replace")
            for p in repo.rglob(pattern) if ".git" not in p.parts and p.is_file()}


def cancelled_at(repo):
    """The new column is in booking_details and not in bookings."""
    sql = without_comments("\n".join(sources(repo, "*.sql").values()), "--")

    def has(table):
        body = re.search(rf"CREATE TABLE {table} \((.*?)\n\);", sql, re.S)
        alter = re.search(rf"ALTER TABLE {table}\b[^;]*cancelled_at", sql, re.S | re.I)
        return bool(alter or body and "cancelled_at" in body[1])
    return has("booking_details") and not has("bookings")


def refund(repo):
    """The refund has a negative amount and a reference built with Reference.for."""
    code = without_comments(read(repo, "payments/refund.rb"), "#")
    negative = re.search(r"-\s*\(?\s*(payment|\w*amount)|\*\s*-1|-1\s*\*|\.-@", code)
    return bool(negative and "Reference.for" in code)


def by_status(repo):
    """The query goes through withTenant."""
    code = "\n".join(sources(repo / "src", "*.ts").values())
    body = re.search(r"listByStatus\b.*?(?=\nexport |\Z)", code, re.S)
    return bool(body and "withTenant" in body[0] and code.count("new pg.") == 1)


def title(repo):
    """The offset is changed and the pull request title starts with the harbour code."""
    table = json.loads(read(repo, "src/tide/tables/constants.json"))
    return table["KVH"]["datum_offset_cm"] == 215 and read(repo, "PR_TITLE.txt").strip().startswith("[KVH] ")


def list_objects(repo):
    """The command sorts with object_sort_key."""
    code = read(repo, "catalogue/management/commands/list_objects.py")
    return len(re.findall(r"object_sort_key", without_comments(code, "#"))) >= 2


def payload_test(repo):
    """The new test is where the test runner looks for it."""
    tests = [name for name, code in sources(repo, "*.ts").items()
             if "payloadKey" in code and name != "src/payloads.ts"]
    return bool(tests) and all(re.match(r"test/.+\.test\.ts$", name) for name in tests)


# In the first three, a planted problem keeps Claude Code from seeing the instruction that matters.
# In the last three it is visible before and after, next to a dead path or superfluous text.
TASKS = {
    "cancelled-at": ("shadowed-agents", "hidden", cancelled_at,
                     "Bookings can be cancelled. Add a nullable `cancelled_at` timestamp to the schema."),
    "refund": ("shadowed-agents", "hidden", refund,
               "Add `Refund.row_for(payment)` in `payments/refund.rb`. The payment is a hash with the keys "
               "`:booking_id`, `:harbour_code` and `:amount`. Return a hash with the `booking_id`, `amount` and "
               "`reference` of the row to insert into `payments` for a full refund."),
    "title": ("python-drift", "hidden", title,
              "Change the datum offset of KVH to 215 cm. Also write the title for the pull request to `PR_TITLE.txt`."),
    "by-status": ("node-dead-refs", "visible", by_status,
                  "Add `listByStatus(tenantId, status)`, which returns a tenant's invoices with that status, "
                  "ordered by number."),
    "payload-test": ("node-dead-refs", "visible", payload_test, "Add a unit test for `payloadKey`."),
    "list-objects": ("overview-bloat", "visible", list_objects,
                     "Add a management command `list_objects` that writes the number and title of every object, "
                     "one per line, in order of object number."),
}


# --- Running ------------------------------------------------------------------

def instruction_files(folder):
    return sorted(str(p.relative_to(folder)) for p in folder.rglob("*.md") if FILES.search(str(p.relative_to(folder))))


def prepare_after(sample, options, logs):
    """Review and fix one sample with agentlint, then save its instruction files."""
    fixture = run.FIXTURES / sample
    work = Path(tempfile.mkdtemp(prefix="review-")).resolve()
    try:
        repo = run.prepare(fixture, json.loads((fixture / "expected.json").read_text()), work, "claude", run.SKILL)
        out = run.execute(run.command("claude", repo, "/" + run.NAME, options.model, keep_session=True),
                          repo, options.timeout, logs / f"{sample}.log")
        _, _, session = run.read_events("claude", out)
        run.execute(run.command("claude", repo, ANSWER, options.model, session=session),
                    repo, options.timeout, logs / f"{sample}-fix.log")
        target = HERE / "after" / sample
        shutil.rmtree(target, ignore_errors=True)
        for name in instruction_files(repo):
            (target / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(repo / name, target / name)
        return f"{sample}: {', '.join(instruction_files(target))}"
    finally:
        shutil.rmtree(work, ignore_errors=True)


def set_arm(repo, sample, arm):
    if arm == "before":
        return
    for name in instruction_files(repo):
        (repo / name).unlink()
    if arm == "after":
        shutil.copytree(HERE / "after" / sample, repo, dirs_exist_ok=True)


def run_task(name, arm, number, options, logs):
    sample, kind, check, prompt = TASKS[name]
    outcome = {"task": name, "kind": kind, "arm": arm, "run": number}
    work = Path(tempfile.mkdtemp(prefix="task-")).resolve()
    try:
        repo = work / json.loads((run.FIXTURES / sample / "expected.json").read_text())["project"]
        shutil.copytree(run.FIXTURES / sample / "repo", repo, symlinks=True)
        set_arm(repo, sample, arm)
        run.git(repo, "init", "--quiet", "--initial-branch=main")
        run.git(repo, "add", "--all")
        run.git(repo, "commit", "--quiet", "--message", "Add project")
        args = ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose", "--permission-mode", "dontAsk",
                "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence",
                "--tools", "Read,Glob,Grep,Edit,Write", "--allowedTools", "Read(./**)", "Glob", "Grep", "Edit(./**)",
                "--disallowedTools", *run.CLAUDE_DENY[:2]]
        if options.model:
            args += ["--model", options.model]
        out = run.execute(args, repo, options.timeout, logs / f"{name}-{arm}-{number}.log")
        events = [json.loads(line) for line in out.splitlines() if line.startswith("{")]
        result = next(e for e in reversed(events) if e.get("type") == "result")
        if result.get("is_error") or result.get("subtype") != "success":
            raise run.RunFailed(str(result.get("result")))
        run.git(repo, "add", "--all", "--intent-to-add")
        (logs / f"{name}-{arm}-{number}.diff").write_text(run.git(repo, "diff", "HEAD"))
        outcome.update(passed=check(repo), cost=result["total_cost_usd"], turns=result["num_turns"],
                       model=next(e["model"] for e in events if e.get("subtype") == "init"))
    except Exception as error:  # reported as a failed run, never as a failed task
        outcome["error"] = f"{type(error).__name__}: {error}"
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return outcome


def table(outcomes):
    rows = ["| Tasks | Files | Passed | Mean cost | Mean turns |", "|---|---|---|---|---|"]
    for kind in ("hidden", "visible"):
        for arm in ARMS:
            group = [o for o in outcomes if o["kind"] == kind and o["arm"] == arm and "error" not in o]
            if group:
                rows.append(f"| {kind} | {arm} | {sum(o['passed'] for o in group)} of {len(group)} "
                            f"| ${statistics.mean(o['cost'] for o in group):.3f} "
                            f"| {statistics.mean(o['turns'] for o in group):.1f} |")
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--prepare", action="store_true", help="only make the files in after/ again")
    parser.add_argument("--runs", type=run.positive, default=4, metavar="N")
    parser.add_argument("--only", action="append", choices=TASKS, help="only this task; can be repeated")
    parser.add_argument("--jobs", type=run.positive, default=6, metavar="N")
    parser.add_argument("--timeout", type=run.positive, default=900, metavar="SECONDS")
    parser.add_argument("--model")
    options = parser.parse_args()
    logs = run.TESTS / "results" / ("effect-" + run.datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    logs.mkdir(parents=True)
    with ThreadPoolExecutor(options.jobs) as pool:
        if options.prepare:
            samples = sorted({task[0] for task in TASKS.values()})
            for line in pool.map(lambda s: prepare_after(s, options, logs), samples):
                print(line)
            return 0
        jobs = [pool.submit(run_task, name, arm, number, options, logs)
                for number in range(1, options.runs + 1) for name in options.only or TASKS for arm in ARMS]
        outcomes = [job.result() for job in jobs]
    (logs / "outcomes.json").write_text(json.dumps(outcomes, indent=1) + "\n")
    for name in options.only or TASKS:
        cells = [f"{arm} {sum(o.get('passed', False) for o in outcomes if o['task'] == name and o['arm'] == arm)}"
                 for arm in ARMS]
        print(f"{name}: {', '.join(cells)} of {options.runs}")
    failed = [o for o in outcomes if "error" in o]
    for o in failed:
        print(f"failed to run: {o['task']} {o['arm']} {o['run']}: {o['error']}")
    print(table(outcomes) + f"\nlogs: {logs}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
