# Tests

Twelve small, invented repositories and a script that runs the skill on them and grades the reports. Three have instruction files without problems, one has no instruction files, and the other eight contain planted problems next to lines that only look like problems.

## Running

**Each run is a real Claude Code or Codex session and uses your own quota.** One pass over all samples is 12 sessions; `--runs 3` makes it 36. You need Python 3 (tested with 3.13), git and the harness you want to test.

```bash
python3 tests/run.py                        # every sample once, in Claude Code
python3 tests/run.py --only terraform-ops   # one sample
python3 tests/run.py --runs 3 --jobs 4
python3 tests/run.py --harness codex
python3 tests/run.py --fix                  # also apply the fixes and check what was lost
```

`python3 tests/run.py --help` lists the other options. The script tests the `SKILL.md` in your working tree, installed as `agentlint-test` in a temporary copy of each sample. Reports and logs go to `tests/results/`, which git ignores. The exit code is 0 only if every run passed.

The grader, the samples, the [CI script](../ci/agentlint.py) and the plugin files have their own tests, which call no model and run on every push:

```bash
python3 -m unittest discover tests
```

## What is graded

Each `expected.json` was written before the first run and lists:

- `seeds`: the planted problems, with the rules, files and wording that count as a hit
- `protected`: lines that must not be cut, and near-misses that must not be reported
- `survive`: text that must still be in an instruction file, or in a file the fixes wrote, after `--fix`
- `secrets`: fake secrets that must not be repeated in the output

A run passes if it finds every seed with at least the expected severity, raises no false alarm, follows the report format, repeats no secret and leaves the repository unchanged. Findings nobody planned are listed for you to read and don't fail the run, except in a repository without problems. A run that crashes, times out or gives no answer counts as failed. With `--fix`, a run with findings must also change something and lose none of the `survive` text.

## What the results don't show

- Whether an agent works better after the fixes. That has [its own test](effect/README.md), which found no difference.
- How it does on your repository. The samples are small and most problems are planted one at a time.
- Whether an explanation is good. Grading uses rule numbers, line numbers and regular expressions, so read the reports when a result surprises you.
- Much from one run. Models vary; compare several runs.
- Every loading rule. The samples cover Claude Code, Codex, Cursor and Copilot files, but not size limits or other tools.

## Limits of the setup

- In Claude Code, the runs load only project settings and no MCP servers, and can use only file reading, search and a few git commands. `--fix` adds edits inside the copy.
- Claude Code doesn't let `--fix` write to `.claude/` in this mode, so a fix that needs a file there can't be completed.
- In Codex, the review runs in the read-only sandbox and `--fix` in the workspace-write one. Your own `~/.codex` settings and `AGENTS.md` still apply and can affect the result.
- `--fix` has to resume the session, so those sessions are saved in your normal session history.
- The samples contain their own `CLAUDE.md` and `AGENTS.md` files. An agent working in this repository may load them when it opens files there.
