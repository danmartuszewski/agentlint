# Research findings

Based on "Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents?" by Gloaguen, Mündler-Sasahara, Müller, Raychev, and Vechev (2026).

Paper: https://arxiv.org/abs/2602.11988

Figures are from version 3 (29 September 2026). See [Corrections](#corrections) for what changed since this project's first release.

## Summary

Context files (AGENTS.md, CLAUDE.md, .cursorrules, etc.) don't generally improve task success rates, while LLM-generated ones increase inference costs by 20%+. Generating elaborate context files is wasted effort.

**What was tested:** Claude Code with Sonnet 4.5, Codex with GPT-5.2 and GPT-5.1 mini, and Qwen Code with Qwen3-30B-Coder, on Python repositories. Newer models may behave differently.

## Quantitative results

| Metric | LLM-generated files | Developer-written files |
|--------|---------------------|------------------------|
| Success rate change | -0.5% (p=0.87) and -2% (p=0.37), not significant | +2.4% avg (p=0.21), not significant |
| Cost increase | 20% and 23%, significant | about 19% avg, significant |
| Additional steps per task | 2.45 and 3.92 | 3.34 |
| Reasoning token increase | 10-22% | 2-20% |

Pairs are for SWE-bench and CTXbench (called AGENTbench in the first version of the paper). Developer-written files were tested on CTXbench only. Source: sections 4.2 and 4.3. The paper's text gives the developer-written cost increase as "at most" 19%, but its Table 2 shows 6-42% depending on the model, averaging about 19%.

## Key findings

### 1. Codebase overviews don't help agents find files

Agents don't discover relevant files faster when given directory listings or architecture descriptions (section 4.3). Most generated files include them anyway: 100% of Sonnet 4.5's, 99% of GPT-5.2's and 95% of Qwen3's, though only 36% of GPT-5.1 mini's.

Removing the overviews from LLM-generated files made no significant difference to success or cost (Appendix B, Table 7). They are low-value content rather than proven harm.

### 2. Redundancy is a likely cause

When existing documentation was removed from repositories, LLM-generated context files improved performance by 2.7% on average (Appendix B; CTXbench, without Claude Code). The files aren't inherently bad; the authors conclude that they mostly repeat existing docs.

### 3. Tool instructions are followed

When context files mention specific tools, agents use them. `uv` was used 1.6 times per task when mentioned and under 0.01 times when not. Repository-specific tools were used 2.5 times per task when mentioned and under 0.05 times when not (section 4.3).

This cuts both ways: agents also follow instructions that cost more than they return. Removing testing instructions from LLM-generated files cut cost significantly on both benchmarks, with no significant change in success. Removing tooling instructions cut cost significantly on SWE-bench only. Table 7 covers GPT-5.2 only.

### 4. LLM-generated files cost more without helping

They lowered success in 5 of 8 settings, but not significantly, and they raised cost significantly. Stronger models did not necessarily generate better files: results were 2% better on one benchmark and 3% worse on the other (section 4.4).

### 5. Developer-written files do better than generated ones

Hand-written files significantly outperformed LLM-generated ones overall (p=0.038). Compared with no file at all, they helped every agent except Claude Code, but the average gain was not significant (section 4.2).

### 6. More exploration != better results

Context files caused agents to execute more tests, read more files, and search more broadly. This increased activity did not translate to higher success rates - just higher costs.

### 7. Length had no clear effect

Developer-written files averaged 641 words, ranging from 24 to 2,003. The study found no clear relation between a file's length and success or cost (Appendix B, Figure 13).

## Which rules this supports

| Rule | Basis |
|------|-------|
| 1. It loads | Tool documentation |
| 2. It is true | Measured for conventions, in the stale-file study below. Paths and commands: judgment |
| 3. It is consistent | Judgment |
| 4. It is in the right place | Tool documentation |
| 5. It isn't a verified duplicate | Partly measured: overviews don't speed up file discovery. Not shown: a gain from removing them. Redundancy as the cause is the authors' interpretation; exploration guidance was not tested separately |
| 6. Tooling and verification are kept | Measured: agents follow it, and some of it adds cost. Not shown: higher success |
| 7. Non-obvious constraints are kept | Authors' advice |
| 8. It isn't generic advice | Judgment |
| 9. It is concrete and scoped | Tool makers' advice and judgment |

Version 1 had two more rules. "Keep it short" was dropped because length had no clear effect. "Never auto-generate the whole file" rests on findings 4 and 5, and is now advice in the README.

## Related research

- **Stale files:** in [a study of 320 runs](https://arxiv.org/abs/2610.30571) with Claude Code and Codex, without a precedence rule, 90.1% of the agents' choices followed an outdated instruction file over the existing code. Codex sometimes rewrote working code to match it. One sentence in the user-level instruction file, giving the conventions in existing code precedence, reversed this. The projects were synthetic. An outdated file may matter more than a long one.

## Our own test

We gave Claude Code six small tasks in four sample repositories: without instruction files, with the original files, and with the files after agentlint's fixes. That made 72 sessions.

- **Before and after agentlint: no difference.** All 24 runs passed with each set of files. Even when the key instruction was in a file Claude Code doesn't load, the agent opened it by itself.
- **Without instruction files:** 16 of 24 passed. The 8 failures were the two tasks that depend on something the code doesn't show.

The samples are tiny and there was no room to improve on a full score, so this doesn't rule out a benefit in larger repositories. It does mean that we can't claim one. See [the test](tests/effect/README.md) for the method and limits.

## Corrections

The first release of this project used version 1 of the paper and overstated some results. Corrected in December 2026:

| Earlier claim | Correction |
|---------------|------------|
| Published in 2025 | First posted in February 2026 |
| Most context files reduce success rates | The drop for LLM-generated files is not statistically significant |
| Developer-written files: +4% | +2.4% in version 3, not significant |
| Agents use mentioned tools 1.6-2.5x more | 1.6 and 2.5 uses per task, against almost none when not mentioned |
| The most effective files averaged 641 words | That is the average of all developer-written files |
| 95-99% of other generated files had overviews | GPT-5.1 mini: 36% |
| LLM-generated files always underperform | They did worse in 5 of 8 settings, not significantly |
| Reasoning tokens: 14-22% for LLM-generated files | 10-22% |

## TL;DR

Include only what agents cannot discover on their own. Everything else is noise.
