#!/usr/bin/env python3
"""agentlint for CI: the checks that need no model.

    python3 ci/agentlint.py [PATH] [--strict] [--ignore REGEX] [--format text|github]

Checks whether instruction files load, whether the paths and scripts they name exist, and whether
they contain a secret. Exit code 1 if there is an error (with --strict, also for a warning).
Needs Python 3.9 or later and nothing else. The agentlint skill covers the rest.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

CODEX_LIMIT = 32 * 1024
ANTIGRAVITY_LIMIT = 24_000
SKIP = {".git", "node_modules", "vendor", "dist", "build", "target", "coverage", "__pycache__", ".venv", "venv",
        "fixtures", "testdata", "templates"}
ROOT_NAMES = {"AGENTS.md", "AGENTS.override.md", "AGENT.md", "CLAUDE.md", "CLAUDE.local.md", "GEMINI.md"}
RULE_FOLDERS = (".claude/rules/", ".cursor/rules/", ".github/instructions/", ".agents/rules/")

SECRETS = [
    ("private key", r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----"),
    ("AWS access key", r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    ("GitHub token", r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,})"),
    ("GitLab token", r"\bglpat-[A-Za-z0-9_-]{20,}"),
    ("Slack token", r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    ("API key", r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{32,}"),
    ("Stripe key", r"\b[rs]k_live_[A-Za-z0-9]{20,}"),
    ("Google API key", r"\bAIza[0-9A-Za-z_-]{35}"),
]
# Documented examples and placeholders, such as AKIA...EXAMPLE or xoxb-your-token-here.
FAKE = re.compile(r"(?i)example|your|token|placeholder|x{6}|\.{3}")
# A line that says a file is missing on purpose, or lives elsewhere, is not wrong.
NOT_HERE = re.compile(
    r"\b(planned|will be|doesn.t exist|does not exist|not yet|no longer|removed|deleted|renamed|deprecated|legacy|former"
    r"|generated|creates?|created|writes?|written|outputs?|produces?|for example|e\.g\.|such as|never|don.t|do not"
    r"|absent|missing|ignored?|gitignored|optional|if (?:it|present|there)|other repo\w*|separate repo\w*|on the server|instead of)\b", re.I)
FILE_ENDING = re.compile(r"\.[A-Za-z][A-Za-z0-9]{0,9}$")
# Not yarn and bun, because "yarn run" and "bun run" also run other things than scripts.
NPM = re.compile(r"\b(?:npm|pnpm) run ([A-Za-z0-9](?:[\w:.-]*\w)?)(?=[.,;:)]*(?:\s|$|[`'\"&|]))")
IMPORTED = re.compile(r"/|\.(?:md|mdc|txt|json|ya?ml|toml)$")
FENCE = re.compile(r"[ \t]*(```|~~~)(?!.*```)")
MAX_BYTES = 2_000_000


class Repo:
    def __init__(self, root):
        self.root = Path(os.path.realpath(root))
        listed = self.git("ls-files", "-z", "--cached", "--others", "--exclude-standard")
        names = [n for n in listed.split("\0") if n and os.path.lexists(self.root / n)]
        if not names:
            for folder, folders, files in os.walk(self.root):
                folders[:] = [f for f in folders if f not in SKIP]
                names += [(Path(folder) / f).relative_to(self.root).as_posix() for f in files]
        self.files = sorted(set(names))
        self.known = set(self.files)
        for name in self.files:
            self.known.update(p.as_posix() for p in Path(name).parents)
        self.history = None

    def git(self, *args):
        """Output of a git command, or nothing if git is missing or fails."""
        try:
            done = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=self.root, capture_output=True)
        except OSError:
            return ""
        return done.stdout.decode(errors="replace") if done.returncode == 0 else ""

    def real(self, name):
        """The path after following links, relative to the root. It starts with .. if it is outside."""
        return Path(os.path.relpath(os.path.realpath(self.root / name), self.root)).as_posix()

    def read(self, name):
        """Text of a regular file inside the repository. Links that lead out of it are not followed."""
        path = self.root / self.real(name)
        if outside(self.real(name)) or not path.is_file():
            return ""
        try:
            with path.open("rb") as file:
                return file.read(MAX_BYTES).decode("utf-8-sig", errors="replace").replace("\r\n", "\n")
        except OSError:
            return ""

    def old_paths(self):
        """Paths that git shows were renamed (with the new name) or deleted."""
        if self.history is None:
            self.history = {}
            log = self.git("log", "--no-show-signature", "-M", "--relative", "--diff-filter=RD", "--name-status",
                           "--format=", "-n", "5000")
            for line in log.splitlines():
                parts = line.split("\t")
                if len(parts) > 1:
                    self.history.setdefault(parts[1], parts[2] if len(parts) > 2 else None)
        return self.history

    def is_instruction_file(self, name):
        parts = name.split("/")
        if SKIP.intersection(parts[:-1]):
            return False
        return (parts[-1] in ROOT_NAMES or name == ".github/copilot-instructions.md" or name in (".cursorrules", ".windsurfrules")
                or any(name.startswith(f) or f"/{f}" in name for f in RULE_FOLDERS) and name.endswith((".md", ".mdc")))


def outside(path):
    return path == ".." or path.startswith("../")


def frontmatter(text):
    """Top-level fields. A field with its value on the next, indented lines gets those lines."""
    match = re.match(r"---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)", text, re.S)
    fields = {}
    for name, value, more in re.findall(r"(?m)^(\w+):[ \t]*(.*)((?:\n(?:[ \t]+|- ).*)*)", match[1] if match else ""):
        value = re.sub(r"(^|\s)#.*", "", value).strip().strip("\"'")
        fields[name] = value or more.strip()
    return fields


def prose(text):
    """The text with fenced blocks emptied, so that line numbers stay the same."""
    lines, fence = [], None
    for line in text.splitlines():
        mark = FENCE.match(line)
        if mark and fence in (None, mark[1]):
            fence = None if fence else mark[1]
            line = ""
        lines.append("" if fence else line)
    return lines


def imports(text):
    """(line number, target) of @path imports, outside code."""
    for number, line in enumerate(prose(text), 1):
        line = re.sub(r"`[^`]*`", "", line)
        for target in re.findall(r"(?:^|\s)@((?:~/|\.{0,2}/)?[\w./-]*[\w-]\.\w+|~/\S+)", line):
            if IMPORTED.search(target):
                yield number, target


def content(text):
    return re.sub(r"\s+", " ", text).strip()


# --- Rule 1: it loads ---------------------------------------------------------

def loaded_by_claude(repo, start):
    """The file and everything it imports."""
    seen, queue = set(), [start]
    while queue:
        name = queue.pop()
        real = repo.real(name)
        if real in seen or outside(real):
            continue
        seen.add(real)
        for _, target in imports(repo.read(name)):
            if not target.startswith(("~", "/")):
                queue.append(os.path.normpath(os.path.join(os.path.dirname(name), target)))
    return seen


def check_loading(repo, files):
    present = set(files)
    for name in files:
        folder, base = os.path.split(name)
        beside = lambda other: os.path.join(folder, other)
        text = repo.read(name)
        if (repo.root / name).is_symlink() and not (repo.root / name).exists():
            yield "error", name, 1, "This is a link to a file that doesn't exist."
            continue
        if base == "AGENTS.md":
            claude = [n for n in (beside("CLAUDE.md"), beside(".claude/CLAUDE.md")) if n in present]
            if claude and content(text):
                real = repo.real(name)
                same = any(content(text) in content(repo.read(n)) for n in claude)
                # "Follow AGENTS.md" is weaker than an import, but nothing is hidden from the agent.
                named = any("AGENTS.md" in repo.read(n) for n in claude)
                if not same and not named and not any(real in loaded_by_claude(repo, n) for n in claude):
                    yield "warning", name, 1, (f"Claude Code skips this file by default, because {claude[0]} exists "
                                               f"and doesn't import it. Add @{os.path.relpath(name, os.path.dirname(claude[0]))} there.")
            override = beside("AGENTS.override.md")
            if override in present and content(text) not in content(repo.read(override)):
                yield "error", name, 1, f"Codex ignores this file, because it reads {override} instead."
        if name.startswith(".cursor/rules/") or "/.cursor/rules/" in name:
            fields = frontmatter(text)
            if name.endswith(".md"):
                yield "error", name, 1, "Cursor's Agents Window ignores .md files here. Rename it to .mdc."
            elif not (fields.get("alwaysApply") == "true" or fields.get("description") or fields.get("globs")):
                yield "warning", name, 1, "Without alwaysApply, globs or description, this rule applies only when mentioned by hand."
        if name.startswith(".github/instructions/") and not name.endswith(".instructions.md"):
            yield "error", name, 1, "Copilot reads only files that end in .instructions.md here."
        if name.startswith(".agents/rules/"):
            if frontmatter(text).get("trigger") not in ("always_on", "model_decision", "glob", "manual"):
                yield "error", name, 1, "Antigravity ignores a rule without a valid trigger."
            if len(text.encode()) > ANTIGRAVITY_LIMIT:
                yield "error", name, 1, f"Antigravity reads only the first {ANTIGRAVITY_LIMIT:,} bytes of this file."
    yield from check_codex_size(repo, present)


def check_codex_size(repo, present):
    """Codex joins one file per folder, from the root down, and stops at 32 KiB."""
    chosen = {}
    for name in present:
        folder, base = os.path.split(name)
        if base == "AGENTS.override.md" or base == "AGENTS.md" and os.path.join(folder, "AGENTS.override.md") not in present:
            chosen[folder] = name
    totals = {}
    for folder in sorted(chosen, key=lambda f: (f.count("/") + bool(f), f)):
        parents = [""] + ["/".join(folder.split("/")[:i]) for i in range(1, folder.count("/") + 1)] if folder else []
        above = max((totals.get(p, 0) for p in parents), default=0)
        totals[folder] = above + len(repo.read(chosen[folder]).encode())
        if above <= CODEX_LIMIT < totals[folder]:
            yield "error", chosen[folder], 1, (f"Codex cuts this off: with the files above it, it is {totals[folder]:,} bytes, "
                                               f"and the default limit is {CODEX_LIMIT:,}.")


# --- Rule 2: it is true -------------------------------------------------------

def package_scripts(repo):
    """Script names in every package.json, because the text rarely says which one it means."""
    scripts = set()
    for name in repo.files:
        if name.rsplit("/", 1)[-1] == "package.json":
            try:
                scripts.update(json.loads(repo.read(name)).get("scripts", {}))
            except (ValueError, AttributeError, TypeError):
                return None  # can't tell
    return scripts


def looks_like_path(text):
    """Only plain relative file paths with a folder: no URL, glob, placeholder, variable, command or package."""
    return (re.fullmatch(r"(?:\.{1,2}/)*[\w.@-]+(?:/[\w.@-]+)+", text) and FILE_ENDING.search(text)
            and not text.startswith("@") and "..." not in text
            and not re.match(r"(?:[\w-]+\.)+(?:com|org|net|io|dev|ai|pl|example)/", text)
            and not re.search(r"(?i)\b(foo|bar|baz|example|my|your|xxx?)\b|path/to|YYYY|NNN|MyComponent|ComponentName", text))


def check_truth(repo, name):
    folder, text = os.path.dirname(name), repo.read(name)
    scripts = package_scripts(repo)
    for number, (line, outside_fence) in enumerate(zip(text.splitlines(), prose(text)), 1):
        if NOT_HERE.search(line):
            continue
        fenced = line != outside_fence
        elsewhere = re.search(r"(?<![\w.:/])(~|/[\w.-]+)/[\w.-]+", line)  # paths next to an absolute one may belong to it
        for span in [line] if fenced else re.findall(r"`([^`]+)`", line):
            for script in NPM.findall(span):
                if scripts and script not in scripts and not re.search(r"(--filter|--prefix|--cwd|--dir|-w |-C |cd )", span):
                    yield "error", name, number, f"No package.json has a script called {script}."
            if not fenced and not elsewhere and looks_like_path(span.strip()):
                yield from check_path(repo, name, number, os.path.normpath(span.strip()))
    if os.path.basename(name).startswith("CLAUDE") or ".claude/rules/" in name:
        for number, target in imports(text):
            path = os.path.normpath(os.path.join(folder, target))
            if target.startswith(("~", "/")) or outside(path) or path in repo.known or (repo.root / path).exists():
                continue
            if not repo.git("check-ignore", "--", path):
                yield "error", name, number, f"The import @{target} points to a file that doesn't exist."


def check_path(repo, name, number, path):
    """Look from the file's folder up to the root. An error only if git shows that the path was here once."""
    folder, places = os.path.dirname(name), []
    while True:
        places.append(os.path.normpath(os.path.join(folder, path)))
        if not folder:
            break
        folder = os.path.dirname(folder)
    if any(outside(p) or p in repo.known or (repo.root / p).exists() for p in places):
        return
    if any(known.endswith("/" + path) for known in repo.known) or repo.git("check-ignore", "--", *places):
        return  # part of a longer path, or ignored by git and so maybe missing only on this machine
    for old in places:
        if old in repo.old_paths():
            new = repo.old_paths()[old]
            what = f"renamed to {new}" if new in repo.known else "deleted or moved"
            yield "error", name, number, f"{path} doesn't exist. Git shows it was {what}."
            return
    first = path.split("/")[0]
    # Without the first folder, the path probably belongs to another place. An empty folder can be a submodule.
    if any(os.path.join(os.path.dirname(p[:-len(path)]), first) in repo.known - set(repo.files) for p in places):
        yield "warning", name, number, f"{path} doesn't exist."


# --- Rule 4: no secrets -------------------------------------------------------

def check_secrets(repo, name):
    for number, line in enumerate(repo.read(name).splitlines(), 1):
        for kind, pattern in SECRETS:
            if any(not FAKE.search(match[0]) for match in re.finditer(pattern, line)):
                yield "error", name, number, f"This looks like a secret ({kind}). Remove it and replace the key; it stays in git history."


# --- Output -------------------------------------------------------------------

def lint(root):
    """Return (instruction files, findings). A finding is (level, file, line, message)."""
    repo = Repo(root)
    files = [name for name in repo.files if repo.is_instruction_file(name)]
    findings, checked = list(check_loading(repo, files)), set()
    for name in files:
        real = repo.real(name)
        if real not in checked:  # a symlink and its target count as one file
            checked.add(real)
            findings += [*check_truth(repo, name), *check_secrets(repo, name)]
    return files, sorted(findings, key=lambda f: (f[0] != "error", f[1], f[2]))


def redact(text):
    """Paths and script names can contain a secret too."""
    for _, pattern in SECRETS:
        text = re.sub(pattern, "[secret]", text)
    return text


def annotated(root, name):
    """The path as GitHub needs it: from the top of the workspace, not from the folder that is checked."""
    path = os.path.relpath(root / name, os.path.realpath(os.environ.get("GITHUB_WORKSPACE") or "."))
    return name if outside(path) else path


def escape(text, extra=""):
    for char in "%\r\n" + extra:
        text = text.replace(char, f"%{ord(char):02X}")
    return text


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path", nargs="?", default=".", type=Path, help="root of the repository (default: here)")
    parser.add_argument("--strict", action="store_true", help="fail on warnings too")
    parser.add_argument("--ignore", action="append", default=[], metavar="REGEX",
                        help="skip findings whose 'file:line: message' matches; can be repeated")
    parser.add_argument("--format", choices=["text", "github"],
                        default="github" if os.environ.get("GITHUB_ACTIONS") == "true" else "text")
    options = parser.parse_args(argv)
    if not options.path.is_dir():
        parser.error(f"{options.path} is not a folder")
    try:
        ignore = [re.compile(pattern) for pattern in options.ignore if pattern]
    except re.error as error:
        parser.error(f"--ignore: {error}")
    sys.stdout.reconfigure(errors="backslashreplace") if hasattr(sys.stdout, "reconfigure") else None

    root = Path(os.path.realpath(options.path))
    files, findings = lint(root)
    findings = [(level, redact(name), number, redact(message)) for level, name, number, message in findings]
    findings = [f for f in findings if not any(p.search(f"{f[1]}:{f[2]}: {f[3]}") for p in ignore)]
    for level, name, number, message in findings:
        if options.format == "github":
            print(f"::{level} file={escape(annotated(root, name), ':,')},line={number},title=agentlint::{escape(message)}")
        else:
            print(f"{name}:{number}: {level}: {message}")
    errors = sum(f[0] == "error" for f in findings)
    print(f"agentlint: {len(files)} instruction files, {errors} errors, {len(findings) - errors} warnings")
    return 1 if errors or options.strict and findings else 0


if __name__ == "__main__":
    sys.exit(main())
