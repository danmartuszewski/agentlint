<p align="center">
  <img src="icon.svg" height="128">
</p>

<h1 align="center">agentlint</h1>

<p align="center">
  A skill for <a href="https://code.claude.com/docs">Claude Code</a> and Codex that reviews the instruction files your AI coding agents read.
</p>

Your `CLAUDE.md`, `AGENTS.md` or Cursor rules might be costing you more than they help. Research shows that these files don't generally improve task success rates, while LLM-generated ones increase costs by 20%+. Agents do follow them closely, though, even when they are out of date.

agentlint reviews all of a repository's instruction files together and asks four questions about each instruction: does it load, is it true, is it in the right place, and does it earn its place?

It reports first, and changes only what you agree to.

## The research

The idea comes from ["Evaluating AGENTS.md"](https://arxiv.org/abs/2602.11988) (Gloaguen et al.), which tested context files across multiple coding agents and benchmarks. Its advice, and the idea behind this project: only include specific instructions beyond what the codebase already tells the agent.

Not every rule below was measured in a study. Some follow the authors' advice or tool documentation, and some are judgment. See [FINDINGS.md](FINDINGS.md) for which is which.

**Does agentlint make agents work better?** Not in [our own small test](tests/effect/README.md): Claude Code solved all six tasks both before and after the fixes, partly because it found the instructions that weren't loaded by itself. What agentlint has been shown to do is find problems in [sample repositories](tests/README.md) without cutting the lines that matter.

## Install

Pick one way per tool. With both the plugin and the single file, the skill is listed twice.

### As a plugin

**Claude Code** (2.1.275 or later)

```
/plugin install agentlint --marketplace danmartuszewski/agentlint
```

On older versions, run `/plugin marketplace add danmartuszewski/agentlint` and then `/plugin install agentlint@agentlint`. To update, run `claude plugin marketplace update agentlint` and `claude plugin update agentlint@agentlint` in a terminal.

**Codex**

```bash
codex plugin marketplace add danmartuszewski/agentlint
codex plugin add agentlint@agentlint
```

### As a single file

It has no dependencies. Run the same command again to update.

**Claude Code, all projects**

```bash
mkdir -p ~/.claude/skills/agentlint
curl -fsSL -o ~/.claude/skills/agentlint/SKILL.md \
  https://raw.githubusercontent.com/danmartuszewski/agentlint/main/.claude/skills/agentlint/SKILL.md
```

**Codex, all projects**

```bash
mkdir -p ~/.agents/skills/agentlint
curl -fsSL -o ~/.agents/skills/agentlint/SKILL.md \
  https://raw.githubusercontent.com/danmartuszewski/agentlint/main/.claude/skills/agentlint/SKILL.md
```

For a single project, run the same commands from its root without `~/`. A tool that reads both folders may list the skill twice.

## Usage

| | Single file | Plugin |
|---|---|---|
| Claude Code | `/agentlint` | `/agentlint:agentlint` |
| Codex | `$agentlint` | Pick it from `/plugins` or with `@` |

Add a path to review one file.

It will:
1. Find every instruction file in the repository
2. Check them against the rules below, and against the code
3. Report findings with a severity, the evidence and a suggested change
4. Ask which ones to apply

If you have no instruction file yet, it interviews you and writes down only your answers.

## In CI

The skill needs a model, so its reports vary a little. For pull requests there is a small script that covers only what can be checked without one:

```yaml
- uses: actions/checkout@v7
  with:
    fetch-depth: 0  # optional: lets it see in git history that a file was renamed or deleted
- uses: danmartuszewski/agentlint@v2.1.0
```

| It reports | Level |
|---|---|
| Files that Codex, Cursor, Copilot or Antigravity ignore or cut off | Error |
| `AGENTS.md` next to a `CLAUDE.md` that doesn't mention it, Cursor rules that never apply on their own | Warning |
| Imports and package scripts that don't exist | Error |
| Paths that don't exist | Error if git history shows they once did, otherwise warning |
| Known kinds of keys and tokens, without printing them | Error |

Errors fail the check. Set `strict: "true"` to fail on warnings too, and `ignore` to skip findings, with one regular expression per line. It needs only Python 3.9 or later, so you can also run it yourself: `python3 ci/agentlint.py path/to/repo`.

It stays quiet when it isn't sure, so a clean result doesn't mean the files are good. It knows only common key formats, and doesn't check files that yours import. For many more scripted checks, see [agnix](https://github.com/agent-sh/agnix) or [ctxlint](https://github.com/YawLabs/ctxlint).

## The rules

| # | Rule | Severity | What it looks for |
|---|------|----------|-----|
| 1 | It loads | HIGH if instructions are lost, otherwise LOW | Files a tool ignores, hides or cuts off |
| 2 | It is true | HIGH for paths and commands, MEDIUM for conventions | Instructions the code no longer matches |
| 3 | It is consistent | MEDIUM | Files that contradict each other |
| 4 | It is in the right place | MEDIUM, or HIGH for secrets and destructive actions | Rules that belong in a hook, a scoped file or a skill |
| 5 | It isn't a verified duplicate | LOW | Overviews, copied docs and exploration guidance |
| 6 | Tooling and verification are kept | LOW | Exact commands stay; expensive ones get a question |
| 7 | Non-obvious constraints are kept | - | Surprising rules stay |
| 8 | It isn't generic advice | LOW | "Write clean code" and similar |
| 9 | It is concrete and scoped | LOW | Vague or overly absolute wording |

agentlint never suggests cutting security, permission, data-protection or verification rules, exact commands, or "use X, not Y" tool choices for looking generic or duplicated.

It knows how Claude Code, Codex, Cursor, Copilot, Antigravity, Gemini CLI and opencode load files. For other tools it reviews the content but makes no claims about loading.

### Changes from version 1

The ten original rules are still here, regrouped. No overviews, no redundancy and no exploration guidance are now rule 5. Minimize requirements is the main question behind every rule. Non-obvious tooling and constraints are rules 6 and 7, generic guidelines rule 8, and imperative wording part of rule 9. "Keep it short" is gone as a rule, because the study found no clear effect of length. "Never auto-generate the whole file" is now how the interview works, and advice in the FAQ below. The X/10 score is gone too, because it had no defined scale.

It no longer looks for `COPILOT.md`, `CODEBASE.md`, `CONTEXT.md` or `rules.md`, unless a tool is configured to read them.

## Example

See [EXAMPLE.md](EXAMPLE.md) for a full version 2 report on a sample repository, and the original version 1 report on a production project.

## FAQ

**How is this different from `/doctor` in Claude Code?**

They overlap. `/doctor` and `/doctor prompt-audit` also find outdated, contradictory, generic and vague instructions. agentlint adds loading across several tools, suggestions for where a rule belongs, and protection for exact commands. It also works outside Claude Code.

**Should I use it in CI?**

Use the [script](#in-ci) there, not the skill. The skill relies on a model's judgment, so results vary slightly between runs.

**Can I let an AI write the whole file?**

Better not. In the research, files made that way cost 20-23% more with no significant gain, and developer-written files outperformed them. If you already have a generated file, review it and prune what the code already shows. agentlint edits and trims what you wrote, and won't write a file from nothing.

## TL;DR

> Include only what agents cannot discover on their own. Everything else is noise.

## License

MIT
