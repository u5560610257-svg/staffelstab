"""Collect the state of a git repository and render it as Markdown."""

import subprocess
from dataclasses import dataclass
from pathlib import Path

from .redact import redact

# Contents of these files are never included, only their names.
PRIVATE = (".env", ".env.*", "*.pem", "*.key", "*.p12", "*.pfx", "id_rsa*", "id_ed25519*")


class HandoffError(Exception):
    pass


@dataclass
class TestResult:
    __test__ = False
    command: str
    code: int  # -1 means timeout
    output: str


def git(repo, *args):
    try:
        done = subprocess.run(
            ["git", "-c", "core.quotepath=false", *args],
            cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
    except FileNotFoundError:
        raise HandoffError("git was not found. Please install it first.") from None
    if done.returncode:
        raise HandoffError(done.stderr.strip() or "git failed")
    return done.stdout.rstrip()


def find_root(path):
    return Path(git(path, "rev-parse", "--show-toplevel"))


def run_tests(repo, command, timeout=600):
    """Run the user's own test command through the shell."""
    try:
        done = subprocess.run(
            command, cwd=repo, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", timeout=timeout,
        )
        return TestResult(command, done.returncode, done.stdout.strip())
    except subprocess.TimeoutExpired:
        return TestResult(command, -1, f"Stopped after {timeout} seconds.")


def shorten(text, limit, keep_end=False):
    if len(text) <= limit:
        return text
    note = f"[... {len(text) - limit} characters left out ...]"
    return f"{note}\n{text[-limit:]}" if keep_end else f"{text[:limit]}\n{note}"


def block(text, lang=""):
    fence = "```"
    while fence in text:
        fence += "`"
    return f"{fence}{lang}\n{text}\n{fence}"


def build(repo, since=None, goal=None, next_step=None, notes=(), tests=None,
          include_diff=True, max_diff=12000):
    """Return (markdown, number_of_redactions)."""
    try:
        git(repo, "rev-parse", "--verify", "HEAD")
        has_head = True
    except HandoffError:
        has_head = False
    if since:
        # Resolving first also stops a value like "--output=x" being read as an option.
        since = git(repo, "rev-parse", "--verify", "--end-of-options", f"{since}^{{commit}}")
        since = since.splitlines()[-1]
    base = since or ("HEAD" if has_head else None)

    branch = git(repo, "branch", "--show-current") or "(detached HEAD)"
    status = git(repo, "status", "--short", "--untracked-files=all")
    parts = ["# AI handoff",
             "You are taking over this work from another assistant. Read this first, check it "
             "against the code, then continue with the next step.",
             f"**Project:** {Path(repo).name}  \n**Branch:** {branch}"]
    if goal:
        parts += ["## Goal", goal]
    parts += ["## Next step", next_step or "Not given. Ask the user before changing code."]
    if notes:
        parts += ["## Notes", "\n".join(f"- {n}" for n in notes)]

    parts.append("## Tests")
    if tests is None:
        parts.append("Not run. Do not assume that they pass.")
    else:
        state = {0: "PASSED", -1: "TIMED OUT"}.get(tests.code, f"FAILED (exit code {tests.code})")
        parts.append(f"**{state}**: `{tests.command}`")
        if tests.code and tests.output:
            # Redact before cutting, so a cut cannot split a secret and hide it.
            parts.append(("OUTPUT", tests.output))

    parts += ["## Uncommitted files", block(status) if status else "None."]
    if has_head:
        args = [f"{since}..HEAD"] if since else ["-5"]
        log = git(repo, "log", "--oneline", "--no-decorate", *args)
        parts += ["## Commits" if since else "## Recent commits", block(log) if log else "None."]
    if base:
        stat = git(repo, "diff", "--no-ext-diff", "--stat", base)
        if stat:
            parts += ["## Changed files", block(stat)]
        if include_diff:
            hidden = [f":(exclude,glob)**/{p}" for p in PRIVATE]
            diff = git(repo, "diff", "--no-ext-diff", "--no-textconv", "--no-color",
                       base, "--", ".", *hidden)
            if diff:
                parts += ["## Diff", ("DIFF", diff)]

    count, out = 0, []
    for part in parts:
        kind, text = part if isinstance(part, tuple) else (None, part)
        text, n = redact(text)
        count += n
        if kind == "OUTPUT":
            text = block(shorten(text, 4000, keep_end=True))
        elif kind == "DIFF":
            text = block(shorten(text, max_diff), "diff")
        out.append(text)
    return "\n\n".join(out) + "\n", count
