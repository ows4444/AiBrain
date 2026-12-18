"""The owner's approval of a spec, a plan step or a decision: what an agent may draft but never decide.

Usage:
    brain approve spec NAME [--dry-run] [--json]
    brain approve step PROJECT ID [--force] [--dry-run] [--json]
    brain approve decision NAME [--dry-run] [--json]
    brain approve page NAME [--dry-run] [--json]
    brain approve waiting [--json]

The owner's: a session runs it only on their yes in a question box whose question names the command
word for word, once (hooks/protect_policy.py); `--force` stays theirs to type with `!`. The wall
refuses any other hand on what it writes. Each
approval is one line of hippocampus/approvals.md, append-only, and one `owner` line in the log:

    2026-12-18 14:02 spec export-csv criteria=1a2b3c4d
    2026-12-18 14:05 step launch ^ship code=3f9a2c1d04b7
    2026-12-18 14:07 step launch ^migrate code=none forced: risk critical: it needs a `run:` check ...
    2026-12-18 14:09 decision pricing
    2026-12-18 14:11 page empty-report-pitfall

spec       a draft spec becomes approved: its criteria must be in the EARS form (`brain check` says),
           and the line holds a hash of them, so `brain check` sees criteria changed after it. A spec
           that says `(supersedes:: [[older]])` marks the older approved spec superseded.
step       the owner's word that a step is done, for the code as it is now. The step's gate must
           hold (steps.gate: a `run:` pass on the current code, and one at all at high or critical
           risk); `--force` closes it past that, and the line and the log say what it was forced
           past. Steps of high or critical risk, or hitl, close only this way.
decision   a decided decision is accepted: specs and plans are held to accepted decisions only. An
           open one is decided first (/decide).
page       a lesson page (`lesson:`), or one an agent built (`by: agent`), is reviewed: it holds, as
           the page says it. The `unverified` tag comes off. A lesson comes back to the owner once
           `reconfirm_days` pass after its last review (from when it was made, for one never
           reviewed), and the same command reconfirms it.
waiting    what waits on the owner's approval: draft specs, open steps only the owner closes,
           decided decisions not yet accepted, pages an agent built that no one reviewed, and lessons
           due to be reconfirmed. It reads only.
"""
import datetime
import hashlib
import os
import re

import runs
import steps
from files import write_whole
from log import write as log_write
from new_page import set_field
from refusal import Refused
from vaultlib import (FRONTMATTER, LINK, Vault, as_list, clock, owner_closes, parse_frontmatter, relations_in,
                      schema_problems)

APPROVALS = os.path.join("hippocampus", "approvals.md")
HEADER = """---
title: Approvals
type: approvals
---

# Approvals

The owner's approvals, one line each, written only by `brain approve`, on the owner's word:
`YYYY-MM-DD HH:MM spec <name> criteria=<hash>`, `... step <project> ^<id> code=<code> [forced: <what>]`,
`... decision <name>`, `... page <name>`. Append only; never edit a previous line.
"""
LINE = re.compile(r"^(\d{4}-\d{2}-\d{2}) (\d\d:\d\d) (spec|step|decision|page) (\S+)(?: \^(\S+))?"
                  r"(?: (criteria|code)=(\S+))?(?: forced: (.+))?$")
CRITERIA = re.compile(r"^## Criteria[ \t]*\n(.*?)(?=^## |\Z)", re.S | re.M)


def criteria_hash(text):
    """Eight hex characters for a spec's `## Criteria`, its white space folded (as the wall folds it)."""
    m = CRITERIA.search(text)
    folded = " ".join(m.group(1).split()) if m else ""
    return hashlib.sha1(folded.encode("utf-8")).hexdigest()[:8]


def read(root):
    """[{day, time, kind, name, step, mark, value, forced}] for each line of the approvals, oldest first."""
    path = os.path.join(root, APPROVALS)
    if not os.path.isfile(path):
        return []
    out = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = LINE.match(line.rstrip("\n"))
            if m:
                out.append(dict(zip(("day", "time", "kind", "name", "step", "mark", "value", "forced"), m.groups())))
    return out


def lines_problems(root):
    """Each line under the approvals' heading that is no approval: the record must stay readable."""
    path = os.path.join(root, APPROVALS)
    if not os.path.isfile(path):
        return []
    with open(path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    body = text.split("\n---\n", 1)[1] if text.startswith("---\n") and "\n---\n" in text else text
    return [f"{APPROVALS}: not an approval line: {line}" for line in body.splitlines()
            if re.match(r"\d{4}-\d{2}-\d{2} ", line) and not LINE.match(line)]


def approved(root, kind, name, step=None):
    """The newest approval of this spec, decision, or step of a project; None when it has none."""
    found = [a for a in read(root) if (a["kind"], a["name"], a["step"]) == (kind, name, step)]
    return found[-1] if found else None


def append(root, line, dry_run):
    if dry_run:
        return
    path = os.path.join(root, APPROVALS)
    exists = os.path.exists(path)
    with open(path, "a+", encoding="utf-8") as fh:
        fh.seek(0)
        text = fh.read()
        lead = "" if not text or text.endswith("\n") else "\n"
        fh.write((HEADER if not exists else lead) + line + "\n")


def with_status(text, status, today):
    """The page's text with `status:` and `updated:` set."""
    head = FRONTMATTER.match(text)
    fields = set_field(set_field(head.group(1), "status", status), "updated", today).rstrip("\n")
    return text[:head.start(1)] + fields + text[head.end(1):]


def stamp(vault):
    """The day and the time of an approval line."""
    return f"{vault.today.isoformat()} {clock().strftime('%H:%M')}"


def page_of(vault, name, kind):
    page = vault.resolve(name.strip("[]"))
    if page is None or page.type != kind:
        raise Refused(f"no {kind} page named '{name}'")
    return page


def approve_spec(vault, name, dry_run):
    spec = page_of(vault, name, "spec")
    status = spec.fields.get("status")
    if status != "draft":
        raise Refused(f"{spec.stem} is {status or 'without a status'}; only a draft spec is approved (a change to an "
                      "approved one is a new spec that supersedes it)")
    text = with_status(spec.text, "approved", vault.today.isoformat())
    problems = schema_problems(text, stem=spec.stem, rel=spec.rel)
    if problems:
        raise Refused(f"{spec.stem} cannot be approved as it is: " + "; ".join(problems))
    replaced = []
    for relation, target in relations_in(spec.body):
        old = vault.resolve(target) if relation == "supersedes" else None
        if old is not None and old.type == "spec" and old.fields.get("status") == "approved":
            replaced.append(old)
    digest = criteria_hash(text)
    line = f"{stamp(vault)} spec {spec.stem} criteria={digest}"
    result = f"criteria {digest}" + (f"; supersedes {', '.join(o.stem for o in replaced)}" if replaced else "")
    logged = log_write(vault.root, "owner", f"approve spec {spec.stem}", pages=[spec.stem] + [o.stem for o in replaced],
                       result=result, dry_run=True)["line"]  # refused here: nothing written
    if not dry_run:
        write_whole(spec.path, text)
        for old in replaced:
            write_whole(old.path, with_status(old.text, "superseded", vault.today.isoformat()))
        append(vault.root, line, dry_run)
        logged = log_write(vault.root, "owner", f"approve spec {spec.stem}",
                           pages=[spec.stem] + [o.stem for o in replaced], result=result)["line"]
    return {"kind": "spec", "name": spec.stem, "approval": line, "superseded": [o.stem for o in replaced],
            "line": logged}


def approve_step(vault, project, sid, force, dry_run):
    proj = steps.project_of(vault, project)
    step = steps.step_of(proj, sid)
    if step["done"]:
        raise Refused(f"^{step['id']} of {proj.stem} is closed already")
    blocked = steps.gate(vault, proj, step)
    if blocked and not force:
        raise Refused(f"^{step['id']} of {proj.stem} is not proven yet: " + "; ".join(blocked)
                      + ". Approve it past that with --force; the record and the log say so")
    try:
        code = runs.code_of(steps.code_folder(proj))
    except Refused:
        code = "none"
    forced = "; ".join(blocked)
    line = f"{stamp(vault)} step {proj.stem} ^{step['id']} code={code}" + (f" forced: {forced}" if blocked else "")
    said = f"by owner approval (code {code})" + (f", forced past: {forced}" if blocked else "")
    closed = steps.change(vault, proj, step, True, said, dry_run)
    append(vault.root, line, dry_run)
    return {"kind": "step", "name": proj.stem, "step": step["id"], "approval": line, "line": closed["line"]}


def approve_decision(vault, name, dry_run):
    page = page_of(vault, name, "decision")
    status = page.fields.get("status")
    if status not in ("decided", "reviewed"):
        raise Refused(f"{page.stem} is {status or 'without a status'}: decide it first (/decide), then accept it")
    if approved(vault.root, "decision", page.stem):
        raise Refused(f"{page.stem} is accepted already")
    line = f"{stamp(vault)} decision {page.stem}"
    logged = log_write(vault.root, "owner", f"approve decision {page.stem}", pages=[page.stem], result="accepted",
                       dry_run=dry_run)["line"]
    append(vault.root, line, dry_run)
    return {"kind": "decision", "name": page.stem, "approval": line, "line": logged}


REVIEWED_TYPES = ("concept", "procedure", "insight")
TAGS = re.compile(r"^tags:[^\n]*(?:\n[ \t]+-[^\n]*)*", re.M)


def without_tag(text, tag):
    """The page's text with one tag taken out of `tags:`, written inline; as it was when it does not carry it."""
    head = FRONTMATTER.match(text)
    if not head:
        return text
    m = TAGS.search(head.group(1))
    if not m:
        return text
    tags = [str(t) for t in as_list((parse_frontmatter(text)[0] or {}).get("tags"))]
    if tag not in tags:
        return text
    kept = "tags: [" + ", ".join(t for t in tags if t != tag) + "]"
    fields = head.group(1)[:m.start()] + kept + head.group(1)[m.end():]
    return text[:head.start(1)] + fields + text[head.end(1):]


def lessons_due(vault):
    """[(page, why)] for each page the owner should look at: one an agent built that no one reviewed, and a lesson
    whose last review (or making, if never reviewed) is `reconfirm_days` old or more."""
    out = []
    for page in sorted((p for p in vault.pages if p.type in REVIEWED_TYPES), key=lambda p: p.stem):
        lesson, agent = page.fields.get("lesson"), page.fields.get("by") == "agent"
        if not (lesson or agent):
            continue
        last = approved(vault.root, "page", page.stem)
        if last is None and agent:
            out.append((page, "the agent's, not reviewed"))
            continue
        if lesson:
            since = parse_day(last["day"]) if last else page.came
            if since is not None and (vault.today - since).days >= vault.tuning.reconfirm_days:
                out.append((page, f"not reconfirmed for {(vault.today - since).days} days"))
    return out


def parse_day(value):
    try:
        return datetime.date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def approve_page(vault, name, dry_run):
    page = vault.resolve(name.strip("[]"))
    if page is None or page.type not in REVIEWED_TYPES or not (page.fields.get("lesson") or
                                                               page.fields.get("by") == "agent"):
        raise Refused(f"'{name}' is no lesson page (`lesson:`) and no page an agent built (`by: agent`); only those "
                      "are reviewed here")
    again = approved(vault.root, "page", page.stem) is not None
    text = without_tag(page.text, "unverified")
    line = f"{stamp(vault)} page {page.stem}"
    said = "reconfirmed" if again else "reviewed"
    logged = log_write(vault.root, "owner", f"approve page {page.stem}", pages=[page.stem], result=said,
                       dry_run=True)["line"]
    if not dry_run:
        if text != page.text:
            write_whole(page.path, text)
        append(vault.root, line, dry_run)
        logged = log_write(vault.root, "owner", f"approve page {page.stem}", pages=[page.stem], result=said)["line"]
    return {"kind": "page", "name": page.stem, "approval": line, "did": said, "line": logged}


def waiting(vault):
    """What waits on the owner's approval: {specs, steps, decisions, pages}, each a list of names (steps
    `project ^id`)."""
    specs = sorted(p.stem for p in vault.of_type("spec") if p.fields.get("status") == "draft")
    open_steps = []
    for proj, plan in sorted(vault.plans().items(), key=lambda kv: kv[0].rel):
        if proj.fields.get("status", "active") == "done":
            continue
        open_steps += [f"{proj.stem} ^{s['id']}" for s in plan["steps"] if not s["done"] and s["id"] and owner_closes(s)]
    accepted = {a["name"] for a in read(vault.root) if a["kind"] == "decision"}
    decisions = sorted(p.stem for p in vault.of_type("decision")
                       if p.fields.get("status") in ("decided", "reviewed") and p.stem not in accepted)
    return {"specs": specs, "steps": open_steps, "decisions": decisions,
            "pages": [page.stem for page, _ in lessons_due(vault)]}


def agent_page_problems(vault):
    """Pages that say an agent built them (`by: agent`) and carry neither the `unverified` tag nor the owner's
    review: they would pass for settled when no one settled them."""
    out = []
    for page in sorted((p for p in vault.pages if p.type in REVIEWED_TYPES and p.fields.get("by") == "agent"),
                       key=lambda p: p.rel):
        tags = [str(t) for t in as_list(page.fields.get("tags"))]
        if "unverified" not in tags and approved(vault.root, "page", page.stem) is None:
            out.append(f"{page.rel}: built by an agent, neither tagged unverified nor reviewed by the owner")
    return out


def spec_problems(vault):
    """What `brain check` says of specs and approvals: an approved or superseded spec with no approval of its own,
    an approved one whose criteria changed after it, a spec that leans on a decision not accepted, a line of the
    record that is no approval."""
    out = lines_problems(vault.root)
    accepted = {a["name"] for a in read(vault.root) if a["kind"] == "decision"}
    for spec in sorted(vault.of_type("spec"), key=lambda p: p.rel):
        status = spec.fields.get("status")
        if status in ("approved", "superseded"):
            mine = approved(vault.root, "spec", spec.stem)
            if mine is None:
                out.append(f"{spec.rel}: {status}, but the owner never approved it (`brain approve spec {spec.stem}`, "
                           "on the owner's yes)")
            elif status == "approved" and mine["value"] != criteria_hash(spec.text):
                out.append(f"{spec.rel}: its criteria changed after the owner approved them")
        m = re.search(r"^## Decisions[ \t]*\n(.*?)(?=^## |\Z)", spec.body, re.S | re.M)
        for target in (LINK.findall(m.group(1)) if m else []):
            page = vault.resolve(target)
            if page is not None and page.type == "decision" and page.stem not in accepted:
                out.append(f"{spec.rel}: leans on [[{page.stem}]], a decision the owner has not accepted")
    return out


def arguments(ap):
    ap.add_argument("kind", choices=("spec", "step", "decision", "page", "waiting"))
    ap.add_argument("name", nargs="?", help="the spec or decision, or the project of a step")
    ap.add_argument("id", nargs="?", help="step: its id")
    ap.add_argument("--force", action="store_true", help="step: approve it past what its gate asks; the record says so")
    ap.add_argument("--dry-run", action="store_true")


def run(root, args):
    vault = Vault(root)
    if args.force and args.kind != "step":
        raise Refused("brain approve: --force is for a step")
    if args.kind == "waiting":
        return dict(waiting(vault), kind="waiting")
    if not args.name or (args.kind == "step") != bool(args.id):
        usage = "brain approve step PROJECT ID" if args.kind == "step" else f"brain approve {args.kind} NAME"
        raise Refused(f"brain approve: write it as `{usage}`")
    try:
        if args.kind == "spec":
            out = approve_spec(vault, args.name, args.dry_run)
        elif args.kind == "step":
            out = approve_step(vault, args.name, args.id, args.force, args.dry_run)
        elif args.kind == "page":
            out = approve_page(vault, args.name, args.dry_run)
        else:
            out = approve_decision(vault, args.name, args.dry_run)
    except Refused as why:
        raise Refused(f"brain approve: {why}") from None
    return dict(out, written=not args.dry_run)


def render(result, args):
    if result["kind"] == "waiting":
        parts = [("specs to approve", result["specs"]), ("steps only you close", result["steps"]),
                 ("decisions to accept", result["decisions"]), ("lessons to review", result["pages"])]
        if not any(names for _, names in parts):
            return "approve: nothing waits on you"
        return "\n".join(f"{label}: {', '.join(names)}" for label, names in parts if names)
    head = ("approved" if result["written"] else "would approve") + f": {result['approval']}"
    out = [head]
    if result.get("superseded"):
        out.append(f"  superseded: {', '.join(result['superseded'])}")
    out.append(f"  {'logged' if result['written'] else 'would log'}: {result['line']}")
    return "\n".join(out)
