---
description: Lint and improve AI agent context files (CLAUDE.md, AGENTS.md, .cursorrules, COPILOT.md) based on empirical research. Use when reviewing, auditing, or creating context files.
---

# agentlint

Analyze and improve AI agent context files (CLAUDE.md, AGENTS.md, .cursorrules, COPILOT.md, etc.) based on empirical research findings.

## When to use

Invoke this skill with `/agentlint` (Claude Code) or `$agentlint` (Codex) when you want to:
- Review and improve an existing agent context file
- Audit a file for common anti-patterns that add cost or noise
- Scaffold a new context file by interviewing you for the non-obvious constraints worth documenting — you supply the content, the skill does not auto-generate it (see Rule 10)

## Instructions

When the user invokes this skill, follow these steps:

### Step 1: Locate the file

If the user provides a path, use it. Otherwise, search for common context files in the current project root:
- `CLAUDE.md`, `.claude/CLAUDE.md`
- `AGENTS.md`, `.github/AGENTS.md`
- `.cursorrules`, `.cursor/rules`
- `COPILOT.md`, `.github/copilot-instructions.md`
- `CODEBASE.md`, `CONTEXT.md`
- `rules.md`, `.windsurfrules`

If multiple files exist, ask the user which one to analyze. If none exist, offer to scaffold one — but per Rule 10, do not auto-generate its contents. Instead, interview the user for the non-obvious tooling and constraints worth documenting (Rules 4-5) and let them supply the actual content.

### Step 2: Analyze against research-backed rules

Read the file and evaluate it against each rule below. For each violation found, note the specific lines/sections and explain why it's problematic.

---

## Rules

These rules build on "Evaluating AGENTS.md" (Gloaguen et al., 2026, https://arxiv.org/abs/2602.11988), an empirical study that tested context files across multiple coding agents and benchmarks. Some rules rest on its measurements, others on its authors' advice or on this project's judgment. When reporting an issue, do not claim more than the rule states: the study found higher cost, not a proven drop in success rate.

Two kinds of lines are protected. Do not report them as redundant, generic or too long, and do not remove them:
- **Safety:** security, permission, data-protection and verification instructions (e.g., "never commit secrets", "do not skip a failing test"), even if they look generic or appear elsewhere. If one is vague, suggest clearer wording that keeps its meaning.
- **Exact tooling:** a specific test command or tool choice ("use X, not Y"), even if it also appears in a manifest, Makefile or README. Rule 4 takes precedence over Rules 2 and 3 here.

### RULE 1: No codebase overviews
**Severity: HIGH**

Remove sections that describe the project's directory structure, list folders/components, or explain the overall architecture. The study found that agents do NOT find relevant files faster with these overviews. Removing them from LLM-generated files made no significant difference to success or cost, so treat this as removing low-value content, not as a proven speed-up.

**Bad:**
```
## Project Structure
src/
  components/ - React UI components
  utils/ - Helper functions
  api/ - Backend API routes
```

**Good:** Omit entirely. Agents discover structure naturally through their tools.

**Exception:** If your project has a genuinely unusual or misleading structure that would confuse a human developer too (e.g., `src/` contains deployment scripts, not source code), a single clarifying sentence is acceptable.

### RULE 2: No redundancy with existing docs
**Severity: HIGH**

Remove anything that duplicates information already in README.md, CONTRIBUTING.md, package.json, pyproject.toml, Makefile, or docs/. Duplicates cost tokens and drift out of date. The study's authors see redundancy as a main reason LLM-generated files don't help: with all other documentation removed, those same files improved results by 2.7% on average.

**Check for overlap with:**
- README.md (setup instructions, project description)
- CONTRIBUTING.md (contribution guidelines)
- Package manifests (dependencies, scripts)
- CI configs (test commands, build steps)
- Existing inline code comments

### RULE 3: Minimize requirements ruthlessly
**Severity: HIGH**

The paper's primary recommendation: context files should contain only specific instructions beyond what is already available in the codebase. Agents follow the instructions they are given, which leads to more testing, broader exploration and higher cost, without a significant gain in success rate. Each line in the file should pass this test:

> "Can the agent figure this out on its own by reading the code?"

If yes, remove it. Only keep what agents CANNOT discover through normal tool use.

### RULE 4: Specify non-obvious tooling
**Severity: MEDIUM**

Agents follow tool-specific instructions with high fidelity: in the study, `uv` was used 1.6 times per task when the file mentioned it and almost never (under 0.01) when it didn't. This project treats it as the most useful content for a context file, though the study did not show that it raises success. Include:
- Package manager preference (e.g., "use uv, not pip" or "use pnpm, not npm")
- Test runner and specific test commands
- Linter/formatter configuration
- Build tooling that isn't obvious from config files
- Repository-specific CLI tools

**Good:**
```
- Use `uv` for all Python package operations, not pip
- Run tests with `pytest -x --tb=short`
- Use `biome` for formatting, not prettier
```

### RULE 5: Document non-obvious constraints
**Severity: MEDIUM**

Include constraints that would surprise a competent developer reading the codebase for the first time:
- Unusual environment requirements
- Non-standard workflows (e.g., "always run migrations before tests")
- Hidden dependencies between modules
- Known gotchas or traps in the codebase
- Required environment variables not documented elsewhere

**Bad:** "Functions should have docstrings" (obvious convention)
**Good:** "The payment module uses a custom ORM - do not use SQLAlchemy directly in src/billing/"

### RULE 6: No exploration guidance
**Severity: MEDIUM**

Remove instructions that tell agents how to explore the codebase (e.g., "start by reading X", "familiarize yourself with Y"). Agents explore naturally and effectively on their own. This rule is a judgment: the study found that context files in general increase steps taken without improving outcomes, but did not test exploration guidance separately.

**Bad:**
```
Before making changes:
1. Read the README
2. Understand the project structure
3. Review existing tests
```

**Good:** Omit entirely. Let the agent decide its own exploration strategy.

### RULE 7: No generic coding guidelines
**Severity: MEDIUM**

Remove universal best practices that any competent LLM already knows:
- "Write clean, readable code"
- "Add error handling"
- "Follow SOLID principles"
- "Use meaningful variable names"
- "Add types/docstrings to new code"

Only include coding conventions that are specific to YOUR project and deviate from standard practices.

### RULE 8: Prefer imperative over descriptive
**Severity: LOW**

Frame instructions as direct commands, not descriptions. Direct commands are easier to follow and to check than narrative explanations. This rule is a judgment, not a finding of the study.

**Bad:** "The project uses a monorepo structure with packages managed by turborepo, where each package has its own test suite that can be run independently."

**Good:** "Run package tests with `turbo test --filter=<package>`"

### RULE 9: Keep it short
**Severity: LOW**

Developer-written files in the study averaged 641 words across ~10 sections, ranging from 24 to 2,003 words. Length had no clear effect on success or cost, so the targets below are a rule of thumb for keeping the file maintainable, not a performance threshold. Aim for:
- Under 800 words total
- Each section: 2-5 lines max
- Prefer bullet points over paragraphs
- No section should require scrolling to read

If your file exceeds 1000 words, check it closely for content that should be removed per rules 1-7. Never cut a line for length alone.

### RULE 10: Never auto-generate the whole file
**Severity: HIGH**

In the study, LLM-generated context files raised cost by 20-23% with no significant effect on success, and developer-written files significantly outperformed them. Stronger models did not necessarily generate better files. Always write context files by hand, informed by actual experience working with agents in the repository. Use AI to help edit or trim, but not to generate from scratch.

Report this rule only when the file or the user says the file was generated. Suggest that the maintainer review what remains after the other fixes; do not rewrite the file from scratch.

---

### Step 3: Generate report

Present findings in this format. Keep the headings and field labels as written:

```
## agentlint report

**File:** <path>
**Word count:** <count> (target: <800)
**Sections:** <count>

### Issues found

#### [SEVERITY] Rule N: <rule name>
Lines/section affected: <reference>
Problem: <brief explanation>
Suggestion: <specific fix>

...

### Score: X/10
<one-line summary; the score is a judgment, not a measurement>
```

If there are no violations, write "No changes needed" under "Issues found" and skip step 4. If length is the only finding, report it without suggesting a cut.

### Step 4: Offer to fix

After presenting the report, ask: "Want me to apply these fixes?" If yes, apply only the fixes listed in the report. When rewriting, follow these principles:
- Remove before adding
- When in doubt, keep the line and ask the user
- Every line must earn its place. Test the "can the agent figure this out?" question for each remaining line, but ask before cutting anything the report did not list
