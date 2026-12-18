#!/usr/bin/env python3
"""PreToolUse: what proves a step, and how much it is trusted, are the owner's to write.

A plan step's `- run: <command>` is a command the brain runs (lib/steps.py), its `risk:` and
`autonomy:` decide whether a check may close it, and the project page's `repo:` says where its
commands run. An agent that could write them could choose what runs, point a check at other code,
or lower a step's risk until its own work closes it. So this wall refuses a Write, Edit or MultiEdit
of a project page (prefrontal/<name>/CLAUDE.md) that would:

    add, change or remove a `run:` line          (which step it is under counts too)
    set, change or remove `repo:`
    lower a step's risk                          low < medium < high < critical
    loosen a step's autonomy                     hitl < hotl < auto
    take away an open step that only the owner may close (high or critical risk, or hitl)

Raising a risk, tightening an autonomy, adding steps, and every other line of the page stay open.
It also refuses any hand but the brain's on hippocampus/runs.md, the record of what was run: a
Write or Edit of it, and the common ways a shell changes a file (rm, sed -i, a redirect, tee, a copy
or a move onto it). A shell command that changes a project page is refused the same way, since this
wall cannot see what it would leave: edit the page with Edit, which it reads.

The shell check is best-effort, as protect_senses' is. Needs nothing but the standard library and
shared.py beside it; runs on its own, or as one of gate.py's walls.
"""
import os
import re

import shared

RUNS = os.path.join("hippocampus", "runs.md")
PROJECT_PAGE = re.compile(r"^prefrontal/[^/]+/claude\.md$", re.I)
RISKS = ("low", "medium", "high", "critical")
AUTONOMIES = ("hitl", "hotl", "auto")  # strictest first
STEP = re.compile(r"^[-*][ \t]+\[([ xX])\][ \t]+(.*?)[ \t]*$")
STEP_ID = re.compile(r"(?:^|[ \t])\^([a-z0-9][a-z0-9-]*)$")
PROPERTY = re.compile(r"^[ \t]+[-*][ \t]+(run|risk|autonomy):[ \t]*(.*?)[ \t]*$")
PLAN_HEADING = re.compile(r"^## Plan(?:[ \t]+\d{4}-\d{2}-\d{2})?[ \t]*$")
REPO = re.compile(r"^repo:[ \t]*(.*?)[ \t]*$", re.M)

RUNS_MESSAGE = ("Blocked: hippocampus/runs.md is the record of what the brain ran for a plan's `run:` checks, and only "
                "`brain step check` writes it, after it runs the command. A result is never typed in: run "
                "`brain step check`.")
SHELL_MESSAGE = ("Blocked: a shell command would change a project page (prefrontal/<name>/CLAUDE.md), and this wall "
                 "cannot see what it would leave there. Make the change with Edit.")


def runs_patterns():
    path = shared.path_to(r"runs\.md")
    return [re.compile(p, re.I | re.M) for p in shared.shell_changes(path) + [
        rf"(?:^|[\s;&|(])(?:cp|mv|rsync|install|ditto|ln)\s[^|;&\n]*{path}"]]


def project_patterns():
    path = r"(?:\./|[\w./-]*/)?prefrontal/[\w.-]+/CLAUDE\.md(?![\w.-])"
    return [re.compile(p, re.I | re.M) for p in shared.shell_changes(path) + [
        rf"(?:^|[\s;&|(])(?:cp|mv|rsync|install|ditto|ln)\s[^|;&\n]*{path}"]]


RUNS_SHELL = runs_patterns()
PROJECT_SHELL = project_patterns()


def plan(text):
    """{step key: {"open", "runs", "risk", "autonomy"}} of the `## Plan` in a page's text. A step's key is its id,
    or its text when it has none; `runs` is its `run:` commands in order."""
    steps, inside, fence, step = {}, False, None, None
    for line in text.splitlines():
        if fence:
            fence = None if line.startswith(fence) else fence
            continue
        if line.startswith(("```", "~~~")):
            fence = line[:3]
            continue
        if line.startswith("## "):
            inside, step = bool(PLAN_HEADING.match(line)), None
            continue
        if not inside or not line.strip():
            continue
        box = STEP.match(line)
        if box:
            named = STEP_ID.search(box.group(2))
            key = named.group(1) if named else box.group(2)
            step = steps.setdefault(key, {"open": box.group(1) == " ", "runs": [], "risk": None, "autonomy": None})
            continue
        prop = PROPERTY.match(line)
        if prop and step is not None:
            if prop.group(1) == "run":
                step["runs"].append(prop.group(2))
            elif step[prop.group(1)] is None:
                step[prop.group(1)] = prop.group(2)
        elif line[0] not in " \t":
            step = None
    return steps


def rank(values, value, default):
    """Where a value stands in its order; one not in it stands as the default does."""
    return values.index(value) if value in values else values.index(default)


def owners(step):
    return rank(RISKS, step["risk"], "low") >= 2 or rank(AUTONOMIES, step["autonomy"], "hotl") == 0


def repo_of(text):
    head = shared.FRONTMATTER.match(text)
    found = REPO.search(head.group(1)) if head else None
    return found.group(1).strip("\"'") if found else ""


def problems(before, after):
    """What the new text of a project page takes from the owner, each said once; empty when nothing."""
    out = []
    if repo_of(before) != repo_of(after):
        out.append("its `repo:` (where the plan's commands run)")
    was, now = plan(before), plan(after)
    runs_was = sorted((k, r) for k, s in was.items() for r in s["runs"])
    runs_now = sorted((k, r) for k, s in now.items() for r in s["runs"])
    if runs_was != runs_now:
        out.append("a `run:` check (a command the brain runs)")
    for key, step in was.items():
        new = now.get(key)
        if new is None:
            if step["open"] and owners(step):
                out.append(f"open step {key}, which only the owner may close")
            continue
        if rank(RISKS, new["risk"], "low") < rank(RISKS, step["risk"], "low"):
            out.append(f"the risk of step {key} (lowered)")
        if rank(AUTONOMIES, new["autonomy"], "hotl") > rank(AUTONOMIES, step["autonomy"], "hotl"):
            out.append(f"the autonomy of step {key} (loosened)")
    return out


def check(data):
    """The wall: a Verdict when the call would write what only the owner writes in a plan, or the runs record."""
    tool, args = data.get("tool_name", ""), data.get("tool_input", {}) or {}
    if tool == "Bash":
        command = str(args.get("command", ""))
        if any(p.search(command) for p in RUNS_SHELL):
            return shared.block("protect_steps", "runs", RUNS_MESSAGE)
        if any(p.search(command) for p in PROJECT_SHELL):
            return shared.block("protect_steps", "project-shell", SHELL_MESSAGE)
        return None
    path = args.get("file_path") or args.get("notebook_path") or ""
    if not path:
        return None
    rel = shared.fold(shared.from_root(path))
    if rel == shared.fold(RUNS):
        return shared.block("protect_steps", "runs", RUNS_MESSAGE)
    if tool not in shared.WRITES or not PROJECT_PAGE.match(rel.replace(os.sep, "/")):
        return None
    full = shared.full_path(path)
    before = ""
    if os.path.isfile(full):
        with open(full, encoding="utf-8", errors="replace") as fh:
            before = fh.read()
    taken = problems(before, shared.text_after(tool, args, before))
    if not taken:
        return None
    return shared.block("protect_steps", "plan", (
        f"Blocked: this edit of {shared.from_root(path)} would change " + "; ".join(taken) + ". What a step runs, "
        "where it runs, and how far it is trusted are the owner's to write. Show them the line to write, by hand "
        "in their editor; raising a risk or tightening an autonomy is open to you."))


if __name__ == "__main__":
    shared.main(("protect_steps", check))
