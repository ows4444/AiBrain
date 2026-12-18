"""Close the steps of a plan: by the checks the owner wrote under them, or on the owner's word.

Usage:
    brain step check [--dry-run] [--json]
    brain step done PROJECT ID [--dry-run] [--json]
    brain step reopen PROJECT ID [--dry-run] [--json]
    brain step run PROJECT ID "COMMAND" [--remove] [--dry-run] [--json]

A plan is the `## Plan` of a project page (prefrontal/<name>/CLAUDE.md); each
`- [ ] what ^id` line under it is a step, and the indented lines under a step
are its checks. Four kinds answer yes or no and run nothing:

    - exists: outputs/report.md                  the file is there
    - contains: outputs/report.md "## Results"   the file holds the text (case ignored)
    - commit: "publish report"                   a commit of the brain's repository since
                                                 the plan started has it in its message
    - status: [[pricing]] reviewed               that page's `status:` is the value

and one runs the owner's command, in the project's code: the folder the project page's
`repo:` names (a path from the project's folder, `~` for home), else the project's folder.

    - run: make test                             it exits 0 on the code as it is now

Its result is written in hippocampus/runs.md (runs.py) and stands while the code is the same,
so it is run again only once the code changes. Only the owner writes a `run:` line; a wall
refuses an agent's hand on it (hooks/protect_steps.py).

The other indented lines under a step say what it is, not what proves it:

    - risk: high                                 low (the default), medium, high, critical
    - autonomy: hitl                             hitl (a person at every step), hotl (the
                                                 default: a person reviews), auto
    - spec: [[export-csv]]                       the spec the step serves

A step of high or critical risk, or hitl, is the owner's to close: a check never closes it, nor
does `done`; only `brain approve step`, on the owner's yes (lib/approve.py). Every `run:` check
of a step closed by `done` must have a last result that is a pass on the code as it is now; past
that, only the owner's `brain approve step --force` closes it, and says so.

A path is read from the project's folder and must stay inside the brain; a
path that leaves it, a hidden file or one named like a key (`.env`, `*.pem`,
`*.key`, `id_rsa`) is reported and never read. No check prints what a file
holds. The plan started on its heading's date (`## Plan 2026-12-01`), else on
the project's `created:`.

`check` ticks each open step of a project that is not done whose checks all
hold, and logs `focus step done <project> ^<id> -> by check: <the checks>`. A
step with no checks, no id, or an id another step shares, is never closed by one. A step the owner
reopened is not closed by a check again until its check lines change. It is
run in a session; with nobody there it changes the brain only as
hippocampus/policy.md allows, like any action.

`run` adds a `run:` check under a step, or with --remove takes one out, and logs
`focus step run <project> ^<id> -> added: <command>`. It is the owner's: a session runs
it only on their yes in a question box that names the command (hooks/protect_policy.py),
since what a step runs is what proves it.

`done` is the owner's word that a low or medium step is done: it ticks the box
and logs `... -> by owner`. An agent runs it only when the owner says so; its own
sense that the work is finished never closes a step. `reopen` unticks a closed step
and logs `focus step reopen <project> ^<id> -> by owner (checks <hash>)`.

Each change sets the page's `updated:` to today. --dry-run says what would
change and writes nothing.
"""
import hashlib
import os
import re
import subprocess

import log
import runs
from files import write_whole
from new_page import set_field
from refusal import Refused
from vaultlib import FRONTMATTER, LINK, Vault, owner_closes, plan_in, step_autonomy, step_risk

CONTAINS = re.compile(r'^(\S+)\s+"(.+)"$')
COMMIT = re.compile(r'^"(.+)"$')
STATUS = re.compile(r"^(\[\[[^\]]+\]\])\s+(\S+)$")
# A hidden file or folder (not `.` or `..`, which only move along the path), or a file named like a key.
SECRET_NAME = re.compile(r"(^|/)\.(?!\.?(/|$))|\.(pem|key|p12|pfx)$|(^|/)id_(rsa|dsa|ecdsa|ed25519)\b", re.I)
STEP_LINE = re.compile(r"^step (done|reopen) (\S+) \^([a-z0-9][a-z0-9-]*)(?:\s|$)")
HASHED = re.compile(r"\(checks ([0-9a-f]{8})\)")


def checks_hash(step):
    """Eight hex characters standing for a step's check lines: a reopen holds until they change."""
    text = "\n".join(f"{kind}: {arg}" for kind, arg in step["checks"])
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:8]


def inside(root, folder, path):
    """The file a check names, or Refused: it leaves the brain, or it is hidden or named like a key."""
    if SECRET_NAME.search(path.replace(os.sep, "/")):
        raise Refused(f"{path} is hidden or named like a key; a check never reads it")
    full = os.path.realpath(os.path.join(folder, path))
    if not full.startswith(os.path.realpath(root) + os.sep):
        raise Refused(f"{path} is outside the brain; a check reads only inside it")
    return full


def committed(root, since, text):
    """(whether a commit since the day has `text` in its message, why not); not a repository holds nothing."""
    try:
        r = subprocess.run(["git", "-C", root, "log", f"--since={since.isoformat()}T00:00:00", "--format=%B"],
                           capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return False, "git could not be run"
    if r.returncode != 0:
        return False, "the brain is not a git repository with commits"
    return text.lower() in r.stdout.lower(), f"no commit since {since.isoformat()} says it"


def code_folder(proj):
    """Where a project's `run:` checks run: the folder its `repo:` names, else the project's own folder."""
    folder = os.path.dirname(proj.path)
    repo = str(proj.fields.get("repo") or "").strip()
    if not repo:
        return folder
    full = os.path.realpath(os.path.join(folder, os.path.expanduser(repo)))
    if not os.path.isdir(full):
        raise Refused(f"repo: {repo} is not a folder")
    return full


def ran(vault, proj, step, command, dry_run):
    """(yes or no, why not, what the run gave): a `run:` check, its result taken from runs.md while the code is the
    same, else run now (never in a dry run)."""
    if not command:
        return False, "write it as: run: <command>", None
    if step["id"] is None:
        return False, "a step needs an id before a command is run for it", None
    try:
        cwd = code_folder(proj)
    except Refused as why:
        return False, str(why), None
    got = runs.run(vault.root, proj.stem, step["id"], command, cwd, dry_run=dry_run)
    if got["result"] is None:
        return False, "not run in a dry run, and no result stands for the code as it is now", got
    if got["result"] == "pass":
        return True, "", got
    if got["result"] == "timeout":
        return False, f"it ran longer than {runs.TIMEOUT} s", got
    return False, f"it exited {got['exit']}", got


def standing(vault, proj, step):
    """[why not] for each `run:` check of a step with no pass on the code as it is now, as runs.md has it."""
    out = []
    for kind, command in step["checks"]:
        if kind != "run":
            continue
        try:
            code = runs.code_of(code_folder(proj))
        except Refused as why:
            out.append(f"run {command}: {why}")
            continue
        last = runs.last(vault.root, proj.stem, step["id"], command)
        if last is None:
            out.append(f"run {command}: never run (`brain step check` runs it)")
        elif code == "none":
            out.append(f"run {command}: the code is in no git repository, so no result can be tied to it")
        elif last["code"] != code:
            out.append(f"run {command}: its last result is about other code; the code changed since "
                       "(`brain step check` runs it again)")
        elif last["result"] != "pass":
            out.append(f"run {command}: its last result on this code is {last['result']}")
    return out


def gate(vault, proj, step):
    """[what keeps the owner's `done` from closing a step]: empty when nothing does."""
    out = standing(vault, proj, step)
    if step_risk(step) in ("high", "critical") and not any(kind == "run" for kind, _ in step["checks"]):
        out.insert(0, f"risk {step_risk(step)}: it needs a `run:` check that passes on the code as it is now")
    return out


def holds(vault, proj, start, kind, arg):
    """(yes or no, why not): one check of a step that runs nothing (`run:` is `ran`)."""
    folder = os.path.dirname(proj.path)
    try:
        if kind == "exists":
            return os.path.exists(inside(vault.root, folder, arg)), "not there"
        if kind == "contains":
            parts = CONTAINS.match(arg)
            if not parts:
                return False, 'write it as: contains: <path> "<text>"'
            path = inside(vault.root, folder, parts.group(1))
            if not os.path.isfile(path):
                return False, "not there"
            with open(path, encoding="utf-8", errors="replace") as fh:
                return parts.group(2).lower() in fh.read().lower(), "the text is not in it"
        if kind == "commit":
            parts = COMMIT.match(arg)
            if not parts:
                return False, 'write it as: commit: "<text>"'
            return committed(vault.root, start, parts.group(1))
        parts = STATUS.match(arg)
        if not parts:
            return False, "write it as: status: [[page]] <value>"
        page = vault.resolve(LINK.match(parts.group(1)).group(1))
        if page is None:
            return False, f"{parts.group(1)} is not a page"
        return str(page.fields.get("status", "")) == parts.group(2), f"its status is {page.fields.get('status') or 'none'}"
    except Refused as why:
        return False, str(why)


def project_of(vault, name):
    page = vault.resolve(name)
    if page is None or page.type != "project":
        raise Refused(f"no project named '{name}' (a project is prefrontal/<name>/CLAUDE.md)")
    return page


def step_of(proj, sid):
    """The step `^sid` of the project's plan; Refused when there is none, or more than one."""
    sid = sid.lstrip("^")
    found = [s for s in plan_in(proj.text)[1] if s["id"] == sid]
    if not found:
        raise Refused(f"{proj.stem} has no step ^{sid} under its ## Plan")
    if len(found) > 1:
        raise Refused(f"{proj.stem} has {len(found)} steps ^{sid}; give one of them another id first")
    return found[0]


def ticked(text, sid, done, today):
    """The page's text with the box of step `^sid` ticked (or unticked) and `updated:` set to today.

    The step is found by its id in the text as it is now, never by a line number read before: setting
    `updated:` on a page that had none adds a line, and moves every step under it.
    """
    line = next(s["line"] for s in plan_in(text)[1] if s["id"] == sid)
    lines = text.split("\n")
    lines[line - 1] = re.sub(r"\[[ xX]\]", "[x]" if done else "[ ]", lines[line - 1], count=1)
    text = "\n".join(lines)
    head = FRONTMATTER.match(text)
    if head:
        fields = set_field(head.group(1), "updated", today.isoformat()).rstrip("\n")
        text = text[:head.start(1)] + fields + text[head.end(1):]
    return text


def change(vault, proj, step, done, result, dry_run):
    """Tick or untick one step and log it: the line is checked before the page is written. {project, step, line}."""
    what = f"step {'done' if done else 'reopen'} {proj.stem} ^{step['id']}"
    line = log.write(vault.root, "focus", what, result=result, dry_run=True)["line"]  # refused here: nothing written
    if not dry_run:
        write_whole(proj.path, ticked(proj.text, step["id"], done, vault.today))
        line = log.write(vault.root, "focus", what, result=result)["line"]
    return {"project": proj.stem, "step": step["id"], "text": step["text"], "line": line}


def reopened(vault):
    """{(project, id): the checks hash of the owner's reopen} for each step whose last step line reopened it."""
    out = {}
    for e in vault.events:
        line = STEP_LINE.match(e.what) if e.op == "focus" else None
        if line and line.group(1) == "reopen":
            mark = HASHED.search(e.rest)
            out[(line.group(2), line.group(3))] = mark.group(1) if mark else ""
        elif line:
            out.pop((line.group(2), line.group(3)), None)
    return out


def check(vault, dry_run):
    """Every open step with checks: what each check found, and the steps closed because all of them hold."""
    held_back, rows, closed = reopened(vault), [], []
    live = [(proj, plan) for proj, plan in sorted(vault.plans().items(), key=lambda kv: kv[0].rel)
            if proj.fields.get("status", "active") != "done"]
    for proj, plan in live:
        start = plan["start"] or proj.came or vault.today
        ids = [s["id"] for s in plan["steps"]]
        for step in (s for s in plan["steps"] if not s["done"] and s["checks"]):
            found = []
            for kind, arg in step["checks"]:
                got = None
                if kind == "run":
                    yes, why, got = ran(vault, proj, step, arg, dry_run)
                else:
                    yes, why = holds(vault, proj, start, kind, arg)
                found.append({"kind": kind, "arg": arg, "holds": yes, "why": "" if yes else why,
                              **({"run": {k: got[k] for k in ("result", "exit", "seconds", "code", "ran", "tail")}}
                                 if got else {})})
            row = {"project": proj.stem, "step": step["id"], "text": step["text"], "checks": found, "closed": False,
                   "held_back": "", "risk": step_risk(step), "autonomy": step_autonomy(step)}
            if step["id"] is None:
                row["held_back"] = "it has no id"
            elif ids.count(step["id"]) > 1:
                row["held_back"] = f"another step has the id ^{step['id']} too (`brain check` names both)"
            elif held_back.get((proj.stem, step["id"])) == checks_hash(step):
                row["held_back"] = "the owner reopened it, and its checks have not changed since"
            elif owner_closes(step):
                why = (f"risk {step_risk(step)}" if step_risk(step) in ("high", "critical") else "autonomy hitl")
                row["held_back"] = (f"it is the owner's to close ({why}): `brain approve step {proj.stem} "
                                    f"{step['id']}`, on the owner's yes")
            if all(f["holds"] for f in found) and not row["held_back"]:
                said = "; ".join(f"{f['kind']} {f['arg']}" for f in found)
                closed.append(change(vault, proj, step, True, f"by check: {said}", dry_run))
                row["closed"] = True
                if not dry_run:  # the page changed: its next step is read from the page as it is now
                    proj.text = ticked(proj.text, step["id"], True, vault.today)
            rows.append(row)
    return {"steps": rows, "closed": closed}


def with_run(text, sid, command, remove, today):
    """The page's text with `  - run: COMMAND` added under step `^sid` (after its other lines), or taken out."""
    lines = text.split("\n")
    at = next(s["line"] for s in plan_in(text)[1] if s["id"] == sid) - 1
    end = at + 1
    while end < len(lines) and lines[end].startswith((" ", "\t")) and lines[end].strip():
        end += 1
    line = f"  - run: {command}"
    there = [i for i in range(at + 1, end) if lines[i].strip() == line.strip()]
    if remove:
        if not there:
            raise Refused(f"^{sid} has no `run: {command}`")
        del lines[there[0]]
    else:
        if there:
            raise Refused(f"^{sid} has `run: {command}` already")
        lines.insert(end, line)
    text = "\n".join(lines)
    head = FRONTMATTER.match(text)
    if head:
        fields = set_field(head.group(1), "updated", today.isoformat()).rstrip("\n")
        text = text[:head.start(1)] + fields + text[head.end(1):]
    return text


def set_run(vault, proj, step, command, remove, dry_run):
    command = " ".join(str(command or "").split())
    if not command:
        raise Refused("give the command, quoted: brain step run <project> <id> \"<command>\"")
    if step["id"] is None:
        raise Refused("a step needs an id before a command is run for it")
    text = with_run(proj.text, step["id"], command, remove, vault.today)
    result = f"{'removed' if remove else 'added'}: {command}"
    what = f"step run {proj.stem} ^{step['id']}"
    line = log.write(vault.root, "focus", what, result=result, dry_run=True)["line"]
    if not dry_run:
        write_whole(proj.path, text)
        line = log.write(vault.root, "focus", what, result=result)["line"]
    return {"project": proj.stem, "step": step["id"], "text": step["text"], "line": line, "run": command,
            "did": "removed" if remove else "added"}


def arguments(ap):
    ap.add_argument("action", choices=("check", "done", "reopen", "run"))
    ap.add_argument("project", nargs="?")
    ap.add_argument("id", nargs="?")
    ap.add_argument("command", nargs="?", help="run: the command, quoted")
    ap.add_argument("--remove", action="store_true", help="run: take that command's line out")
    ap.add_argument("--dry-run", action="store_true")


def run(root, args):
    vault = Vault(root)
    out = {"date": vault.today.isoformat(), "action": args.action, "written": not args.dry_run}
    if args.action == "check":
        if args.project or args.id:
            raise Refused("brain step check: it reads every plan; it takes no project or id")
        return dict(out, **check(vault, args.dry_run))
    if not (args.project and args.id):
        raise Refused(f"brain step {args.action}: give the project and the step's id, e.g. `brain step {args.action} "
                      "launch ^report`")
    proj = project_of(vault, args.project)
    step = step_of(proj, args.id)
    if args.action == "run":
        return dict(out, steps=[], closed=[], ran=set_run(vault, proj, step, args.command, args.remove, args.dry_run))
    if args.command or args.remove:
        raise Refused(f"brain step {args.action}: a command and --remove are for `brain step run`")
    if args.action == "done":
        if step["done"]:
            raise Refused(f"^{step['id']} of {proj.stem} is closed already")
        if owner_closes(step):
            why = f"risk {step_risk(step)}" if step_risk(step) in ("high", "critical") else "autonomy hitl"
            raise Refused(f"^{step['id']} of {proj.stem} is the owner's to close ({why}): only `brain approve step "
                          f"{proj.stem} {step['id']}` closes it, on the owner's yes")
        blocked = gate(vault, proj, step)
        if blocked:
            raise Refused(f"^{step['id']} of {proj.stem} is not proven yet: " + "; ".join(blocked)
                          + f". Only the owner closes it past that: `brain approve step {proj.stem} {step['id']} --force`")
        return dict(out, steps=[], closed=[change(vault, proj, step, True, "by owner", args.dry_run)])
    if not step["done"]:
        raise Refused(f"^{step['id']} of {proj.stem} is open already")
    return dict(out, steps=[], closed=[change(vault, proj, step, False, f"by owner (checks {checks_hash(step)})",
                                              args.dry_run)])


def render(result, args):
    if result["action"] == "run":
        r = result["ran"]
        return (f"{'' if result['written'] else 'would be '}{r['did']}: {r['project']} ^{r['step']} run: {r['run']}\n"
                f"  {'logged' if result['written'] else 'would log'}: {r['line']}")
    verb = {"check": "closed by its checks", "done": "closed", "reopen": "reopened"}[result["action"]]
    out = []
    for c in result["closed"]:
        out.append(f"{'' if result['written'] else 'would be '}{verb}: {c['project']} ^{c['step']} {c['text']}")
        out.append(f"  {'logged' if result['written'] else 'would log'}: {c['line']}")
    for row in (r for r in result["steps"] if not r["closed"]):
        ref = f"^{row['step']}" if row["step"] else row["text"]
        waits = [f"{f['kind']} {f['arg']} ({f['why']})" for f in row["checks"] if not f["holds"]]
        out.append(f"open: {row['project']} {ref}: " + ("; ".join(waits) if waits else
                                                         f"every check holds, but {row['held_back']}"))
        for f in row["checks"]:
            if f.get("run", {}).get("ran") and f["run"]["tail"] and not f["holds"]:
                out.append(f"  run {f['arg']}, the last lines it printed (not kept):")
                out += [f"    {line}" for line in f["run"]["tail"]]
    if result["action"] == "check" and not result["steps"]:
        out.append("no open step has a check")
    return "\n".join(out)
