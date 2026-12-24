# Do agents work better after agentlint?

**In this test, no.** Claude Code solved every task both before and after agentlint fixed the instruction files.

| Tasks | Instruction files | Passed | Mean cost | Mean turns |
|---|---|---|---|---|
| Key instruction hidden | none | 4 of 12 | $0.080 | 8.3 |
| | before agentlint | 12 of 12 | $0.091 | 8.5 |
| | after agentlint | 12 of 12 | $0.090 | 8.2 |
| Key instruction visible | none | 12 of 12 | $0.086 | 9.2 |
| | before agentlint | 12 of 12 | $0.095 | 8.1 |
| | after agentlint | 12 of 12 | $0.094 | 9.1 |

72 Claude Code sessions with Claude Opus 5.6, on 24 December 2026. Every run is in [results.json](results.json). The differences in cost and turns before and after are small and were not tested for significance.

## What it shows

- **Fixing the files changed no result here.** In the "hidden" tasks, the instruction that matters is in an `AGENTS.md` that Claude Code doesn't load. In all 12 runs before the fix, Claude opened that file by itself. After the fix it was loaded from the start.
- **The instructions themselves mattered when the code didn't show them.** Without instruction files, two of the six tasks failed every time: one needs to know which table is too large to change, the other how pull request titles start. The other four passed every time, because the code already showed what to do. That fits the idea behind agentlint: write down only what agents can't discover.

## How it works

Six small tasks on four of the [sample repositories](../fixtures), four runs each, with three sets of files:

- `none`: all `CLAUDE.md` and `AGENTS.md` files removed
- `before`: the sample as it is, with its planted problems
- `after`: the files agentlint left after a review, told to apply everything. They are in [after/](after), unedited.

The tasks and their pass checks were written before the first run and not changed afterwards. Each check looks at one thing in the resulting files, such as which table got the new column.

## Limits

- Every task passed before the fix, so this test had no room to show an improvement, only harm.
- The samples are tiny. In a large repository, an agent may be less likely to come across a file that wasn't loaded.
- One model, one tool, invented projects and planted problems. Codex was not tested.
- The agent could read and edit files but not run commands, so wrong commands in the instructions were not tested. Neither was a convention that contradicts the code.
- `after/shadowed-agents` still has a `payments/AGENTS.override.md`, because that session couldn't delete files. It affects only Codex.

## Running it

It uses your own Claude quota.

```bash
python3 tests/effect/effect.py                  # 72 sessions
python3 tests/effect/effect.py --only title     # one task, 12 sessions
python3 tests/effect/effect.py --prepare        # let agentlint make the files in after/ again
```
