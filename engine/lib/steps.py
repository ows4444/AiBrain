"""Close the steps of a plan: by the checks the owner wrote under them, or on the owner's word.

Usage:
    brain step check [--dry-run] [--json]
    brain step done PROJECT ID [--dry-run] [--json]
    brain step reopen PROJECT ID [--dry-run] [--json]

A plan is the `## Plan` of a project page (prefrontal/<name>/CLAUDE.md); each
`- [ ] what ^id` line under it is a step, and the indented lines under a step
are its checks. Four kinds, each answering yes or no and running nothing:

    - exists: outputs/report.md                  the file is there
    - contains: outputs/report.md "## Results"   the file holds the text (case ignored)
    - commit: "publish report"                   a commit of the brain's repository since
                                                 the plan started has it in its message
    - status: [[pricing]] reviewed               that page's `status:` is the value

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

`done` is the owner's word that a step is done: it ticks the box and logs
`... -> by owner`. An agent runs it only when the owner says so; its own sense
that the work is finished never closes a step. `reopen` unticks a closed step
and logs `focus step reopen <project> ^<id> -> by owner (checks <hash>)`.

Each change sets the page's `updated:` to today. --dry-run says what would
change and writes nothing.
"""
import hashlib
import os
import re
import subprocess

import log
from files import write_whole
from new_page import set_field
from refusal import Refused
from vaultlib import FRONTMATTER, LINK, Vault, plan_in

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


def holds(vault, proj, start, kind, arg):
    """(yes or no, why not): one check of a step, read and never run."""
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
                yes, why = holds(vault, proj, start, kind, arg)
                found.append({"kind": kind, "arg": arg, "holds": yes, "why": "" if yes else why})
            row = {"project": proj.stem, "step": step["id"], "text": step["text"], "checks": found, "closed": False,
                   "held_back": ""}
            if step["id"] is None:
                row["held_back"] = "it has no id"
            elif ids.count(step["id"]) > 1:
                row["held_back"] = f"another step has the id ^{step['id']} too (`brain check` names both)"
            elif held_back.get((proj.stem, step["id"])) == checks_hash(step):
                row["held_back"] = "the owner reopened it, and its checks have not changed since"
            if all(f["holds"] for f in found) and not row["held_back"]:
                said = "; ".join(f"{f['kind']} {f['arg']}" for f in found)
                closed.append(change(vault, proj, step, True, f"by check: {said}", dry_run))
                row["closed"] = True
                if not dry_run:  # the page changed: its next step is read from the page as it is now
                    proj.text = ticked(proj.text, step["id"], True, vault.today)
            rows.append(row)
    return {"steps": rows, "closed": closed}


def arguments(ap):
    ap.add_argument("action", choices=("check", "done", "reopen"))
    ap.add_argument("project", nargs="?")
    ap.add_argument("id", nargs="?")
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
    if args.action == "done":
        if step["done"]:
            raise Refused(f"^{step['id']} of {proj.stem} is closed already")
        return dict(out, steps=[], closed=[change(vault, proj, step, True, "by owner", args.dry_run)])
    if not step["done"]:
        raise Refused(f"^{step['id']} of {proj.stem} is open already")
    return dict(out, steps=[], closed=[change(vault, proj, step, False, f"by owner (checks {checks_hash(step)})",
                                              args.dry_run)])


def render(result, args):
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
    if result["action"] == "check" and not result["steps"]:
        out.append("no open step has a check")
    return "\n".join(out)
