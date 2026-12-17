"""The next step of every plan, the plans that have stopped moving first.

Usage:
    brain next [--json]

One line for each project that is not done and has an open step under its
`## Plan` (prefrontal/<name>/CLAUDE.md): the project, its first open step with
its id, and how many days since a step of it was closed. A plan with no step
closed for `stall_days` (7 unless hippocampus/tuning.md says otherwise) has
stalled, and stalled plans come first, the longest quiet first. With no step
closed yet, the days count from the plan's start: the date on its heading
(`## Plan 2026-12-01`), else the project's `created:`. A step closed through
`brain log focus "step done <project> ^<id>"` has that line's day; one ticked
by hand on the page has the page's `updated:`. Plans whose every step is done
are named after the rest.

It reads only. Which step is done is the owner's to say, or a check's under
the step; never an agent's.
"""
from vaultlib import Vault


def arguments(ap):
    pass


def run(root, args):
    vault = Vault(root)
    plans = vault.plan_report()

    def row(p):
        step = p["next"]
        return {"project": p["project"], "page": p["page"],
                "next": {"id": step["id"], "text": step["text"], "line": step["line"]},
                "open": p["open"], "done": p["done"],
                "last_closed": p["last_closed"].isoformat() if p["last_closed"] else None,
                "since": p["since"].isoformat(), "days": p["days"], "stalled": p["stalled"]}

    return {"date": vault.today.isoformat(), "stall_days": vault.tuning.stall_days,
            "plans": [row(p) for p in plans if p["next"]],
            "finished": [p["project"] for p in plans if not p["next"]]}


def quiet_said(p):
    """`no step closed for 12 days`, `last step closed 2 days ago`, or for a plan none of whose steps has closed,
    `no step closed yet, 3 days since it started`."""
    days = f"{p['days']} day{'' if p['days'] == 1 else 's'}"
    if p["last_closed"] is None:
        return f"no step closed yet, {days} since it started"
    return f"no step closed for {days}" if p["stalled"] else f"last step closed {days} ago"


def render(result, args):
    plans = result["plans"]
    if not plans:
        head = f"next, {result['date']}: no plan has an open step"
        return head + (f" ({', '.join(result['finished'])}: every step done)" if result["finished"] else "")
    stalled = sum(p["stalled"] for p in plans)
    out = [f"next, {result['date']}: {len(plans)} plan{'s' if len(plans) != 1 else ''} with an open step"
           + (f", {stalled} stalled (no step closed for {result['stall_days']} days or more)" if stalled else "")]
    width = max(len(p["project"]) for p in plans)
    ids = max(len(f"^{p['next']['id']}") if p["next"]["id"] else len("(no id)") for p in plans)
    for p in plans:
        step = p["next"]
        name = f"^{step['id']}" if step["id"] else "(no id)"
        out.append(f"  {p['project']:<{width}}  {name:<{ids}}  {step['text']}  "
                   f"({'stalled: ' if p['stalled'] else ''}{quiet_said(p)}; "
                   f"{p['done']} of {p['open'] + p['done']} done)")
    if result["finished"]:
        out.append(f"every step done: {', '.join(result['finished'])}")
    return "\n".join(out)
