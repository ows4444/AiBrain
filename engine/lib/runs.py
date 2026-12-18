"""The record of every `run:` check: what the brain ran for a step, where, on which code, and what came of it.

A plan step's `- run: <command>` check (steps.py) is the one check that runs something: the
owner's command, in the project's code (the project page's `repo:`, else the project's folder),
by `brain step check` and nothing else. Each time it runs, one line is added to
hippocampus/runs.md:

    2026-12-18 14:02 launch ^report pass exit=0 12s code=3f9a2c1d04b7 run: make test

`code` stands for the code as it was when the command ran: the commit, then `+` and a hash of
every change not committed (tracked and untracked files) when there are any; `none` outside a git
repository. While the code is the same, the last result stands and the command is not run again;
once the code changes, a pass is about other code and the command runs again. A result is never
taken from an agent's word: only a line here, written by the brain after it ran the command, is
one.

What the command printed is not kept (it could hold anything); its last lines are shown once, to
whoever ran the check. The page is append-only: `brain check` fails on a line changed or removed
since the last commit, and a wall refuses any other hand on it (hooks/protect_steps.py).
"""
import hashlib
import os
import re
import subprocess
import time

from vaultlib import clock

RUNS = os.path.join("hippocampus", "runs.md")
HEADER = """---
title: Runs
type: runs
---

# Runs

Every `run:` check of a plan step, one line each, as the brain ran it:
`YYYY-MM-DD HH:MM <project> ^<step> pass|fail|timeout exit=<n> <seconds>s code=<commit[+changes]|none> run: <command>`.
Written only by `brain step check`; a result is never typed in. Append only; never edit a previous line.
"""
LINE = re.compile(r"^(\d{4}-\d{2}-\d{2}) (\d\d:\d\d) (\S+) \^(\S+) (pass|fail|timeout) exit=(-?\d+|none) (\d+)s "
                  r"code=(\S+) run: (.+)$")
TIMEOUT = 900  # seconds one command may take
TAIL = 5  # lines of what it printed, shown and not kept


def git(cwd, *args, binary=False):
    """What a git command printed in `cwd`, or None when it could not run or failed."""
    try:
        r = subprocess.run(["git", "-C", cwd, *args], capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    return r.stdout if binary else r.stdout.decode("utf-8", "replace")


def code_of(cwd):
    """What stands for the code in `cwd` now: the commit (12 characters), then `+` and a hash of what is not
    committed when anything is; `none` outside a git repository or before its first commit."""
    head = git(cwd, "rev-parse", "HEAD")
    if not head:
        return "none"
    code = head.strip()[:12]
    changes = git(cwd, "diff", "HEAD", "--binary", binary=True) or b""
    untracked = git(cwd, "ls-files", "--others", "--exclude-standard", "-z", binary=True) or b""
    if not changes and not untracked:
        return code
    h = hashlib.sha256(changes)
    top = (git(cwd, "rev-parse", "--show-toplevel") or cwd).strip()
    for name in sorted(n for n in untracked.split(b"\0") if n):
        h.update(b"\0" + name + b"\0")
        try:
            with open(os.path.join(top, name.decode("utf-8", "replace")), "rb") as fh:
                h.update(hashlib.sha256(fh.read()).digest())
        except OSError:
            h.update(b"unreadable")
    return f"{code}+{h.hexdigest()[:8]}"


def read(root):
    """[{day, time, project, step, result, exit, seconds, code, command}] for every line of the record, oldest first."""
    path = os.path.join(root, RUNS)
    if not os.path.isfile(path):
        return []
    out = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = LINE.match(line.rstrip("\n"))
            if m:
                out.append(dict(zip(("day", "time", "project", "step", "result", "exit", "seconds", "code", "command"),
                                    m.groups())))
    return out


def last(root, project, step, command):
    """The newest line for this command of this step, or None."""
    found = [r for r in read(root) if (r["project"], r["step"], r["command"]) == (project, step, command)]
    return found[-1] if found else None


def append(root, line):
    """Add one line at the end of the record; a record that is not there gets its heading first."""
    path = os.path.join(root, RUNS)
    exists = os.path.exists(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a+", encoding="utf-8") as fh:
        fh.seek(0)
        text = fh.read()
        lead = "" if not text or text.endswith("\n") else "\n"
        fh.write((HEADER if not exists else lead) + line + "\n")


def run(root, project, step, command, cwd, dry_run=False):
    """{result, exit, seconds, code, ran, tail, line}: the command's result for this step on the code as it is now.

    The last line for it stands when the code is the same and known (`ran` False); otherwise the command
    runs in `cwd` and its line is added. A dry run never runs a command: with no result that stands,
    `result` is None.
    """
    code = code_of(cwd)
    before = last(root, project, step, command)
    if before and code != "none" and before["code"] == code:
        return {"result": before["result"], "exit": before["exit"], "seconds": int(before["seconds"]), "code": code,
                "ran": False, "tail": [], "line": None}
    if dry_run:
        return {"result": None, "exit": None, "seconds": 0, "code": code, "ran": False, "tail": [], "line": None}
    started = time.monotonic()
    try:
        done = subprocess.run(command, shell=True, cwd=cwd, capture_output=True, text=True, errors="replace",
                              timeout=TIMEOUT, stdin=subprocess.DEVNULL)
        result, exit_code = ("pass" if done.returncode == 0 else "fail"), str(done.returncode)
        printed = (done.stdout or "") + (done.stderr or "")
    except subprocess.TimeoutExpired as late:
        result, exit_code = "timeout", "none"
        printed = (late.stdout or b"").decode("utf-8", "replace") if isinstance(late.stdout, bytes) else (late.stdout or "")
    seconds = int(round(time.monotonic() - started))
    now = clock()
    line = (f"{now.date().isoformat()} {now.strftime('%H:%M')} {project} ^{step} {result} exit={exit_code} "
            f"{seconds}s code={code} run: {command}")
    append(root, line)
    return {"result": result, "exit": exit_code, "seconds": seconds, "code": code, "ran": True,
            "tail": printed.rstrip("\n").splitlines()[-TAIL:], "line": line}
