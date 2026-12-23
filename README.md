<p align="center">
  <img src="icon.svg" height="128">
</p>

<h1 align="center">agentlint</h1>

<p align="center">
  A <a href="https://docs.anthropic.com/en/docs/claude-code">Claude Code</a> skill that lints AI agent context files.
</p>

Your `CLAUDE.md`, `AGENTS.md`, or `.cursorrules` might be costing you more than it helps. Research shows that context files don't generally improve task success rates, while LLM-generated ones increase costs by 20%+.

agentlint checks your file against 10 rules that build on that research and tells you what to fix.

## The research

Based on ["Evaluating AGENTS.md"](https://arxiv.org/abs/2602.11988) (Gloaguen et al.), which tested context files across multiple coding agents and benchmarks. Its advice, and the idea behind this project: only include specific instructions beyond what the codebase already tells the agent.

Not every rule below was measured in the study. Some follow its authors' advice, and some are judgment. See [FINDINGS.md](FINDINGS.md) for the full breakdown and which is which.

## Install

### Global (available in all projects)

```bash
mkdir -p ~/.claude/skills/agentlint
curl -o ~/.claude/skills/agentlint/SKILL.md \
  https://raw.githubusercontent.com/danmartuszewski/agentlint/main/.claude/skills/agentlint/SKILL.md
```

### Per project

```bash
# From your project root
mkdir -p .claude/skills/agentlint
curl -o .claude/skills/agentlint/SKILL.md \
  https://raw.githubusercontent.com/danmartuszewski/agentlint/main/.claude/skills/agentlint/SKILL.md
```

## Usage

In Claude Code, run:

```
/agentlint
```

It will:
1. Find your context file (CLAUDE.md, AGENTS.md, .cursorrules, etc.)
2. Check it against the 10 rules below
3. Report issues with severity and specific fixes
4. Offer to rewrite the file

## The 10 rules

| # | Rule | Severity | Why |
|---|------|----------|-----|
| 1 | No codebase overviews | HIGH | Agents don't find files faster with them |
| 2 | No redundancy with existing docs | HIGH | Duplicated info costs tokens and drifts out of date |
| 3 | Minimize requirements | HIGH | Agents act on what you write, which adds cost without a significant gain |
| 4 | Specify non-obvious tooling | MEDIUM | Agents reliably use the tools you name, and rarely use them otherwise |
| 5 | Document non-obvious constraints | MEDIUM | Only include what agents can't discover alone |
| 6 | No exploration guidance | MEDIUM | Agents explore fine on their own |
| 7 | No generic coding guidelines | MEDIUM | LLMs already know best practices |
| 8 | Prefer imperative over descriptive | LOW | Direct commands over narrative explanations |
| 9 | Keep it short | LOW | Easier to maintain; under 800 words is a rule of thumb |
| 10 | Never auto-generate the whole file | HIGH | LLM-generated files cost 20-23% more, and developer-written ones did better |

agentlint does not cut security, permission, data-protection or verification instructions, exact test commands, or "use X, not Y" tool choices for looking generic or duplicated.

## Example

See [EXAMPLE.md](EXAMPLE.md) for a real-world report that cut an AGENTS.md from 2,202 to 268 words (88% reduction).

## FAQ

**Doesn't using agentlint violate Rule 10?**

No. Rule 10 forbids *auto-generating the whole file from scratch* — in the research, files made that way cost 20-23% more with no significant gain, and developer-written files outperformed them. agentlint does the opposite: it audits and trims a file *you* wrote, stripping out the bloat that LLM-generated files are full of. The rule itself says to "use AI to help edit or trim," which is exactly what this does. If agentlint had to write your `CLAUDE.md` from nothing, *that* would violate Rule 10 — which is why it doesn't. When no file exists, it interviews you for the non-obvious constraints worth documenting rather than generating content for you.

## TL;DR

> Include only what agents cannot discover on their own. Everything else is noise.

## License

MIT
