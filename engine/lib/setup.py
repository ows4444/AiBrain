"""Where this brain's settings stand, on one screen, and how to change each.

Usage:
    brain setup [--json]

One line for each setting a brain has from its first day:

    sessions kept   whether each session here is kept as a note for /ingest (the `session` action)
    upkeep          what may run with nobody there (index, snapshot, work) and what runs it: a
                    schedule, or nothing on this machine (a brain in ~/Desktop, ~/Documents or
                    ~/Downloads cannot have one without Full Disk Access)
    door            the synced folder notes come in through from the phone, or none
    keep-out        how many phrases no page may hold (never which)
    owner           who the brain is kept for, and their live goals
    character       how the brain speaks, or the rules alone
    agents          how hard the helper agents think: the preset of hippocampus/agents.md, and
                    which agents have a line of their own (`brain agents` shows each)
    numbers         the thresholds this brain holds at its own values, and whether the
                    calibration checkpoint has come: that is when they are set, never before

and whether `/setup` was done (its `owner setup` log line). Each line says how
to change it. A line that starts with `!` is the owner's to type in the prompt:
`hippocampus/policy.md` and `hippocampus/keep-out.md` are theirs to write, and a
session is refused when it tries.

Reads only.
"""
import os

import schedule
from agent_settings import settings_of
from door import door_of
from vaultlib import (OWNER_FILE, Vault, character_lines, keep_out_of, owner_goals, owner_text, policy_of,
                      under_title)

UPKEEP = ("index", "snapshot", "work")  # what may run with nobody there, by the owner's leave
OWNER_SHOWN = 50  # characters of the first thing OWNER.md says, on its line


def owner_said(root):
    """The first thing OWNER.md says of its owner, or "" when it says nothing yet (its `_..._` placeholders only)."""
    if not os.path.exists(os.path.join(root, OWNER_FILE)):
        return ""
    for line in under_title(owner_text(root)).splitlines():
        line = line.strip().lstrip("-* ").strip()
        if line and not line.startswith(("#", "_")):
            return line if len(line) <= OWNER_SHOWN else line[:OWNER_SHOWN - 1].rstrip() + "…"
    return ""


def done_on(vault):
    """The day `/setup` was last done, by its `owner setup` log line; None when it never was."""
    return max((e.day for e in vault.events if e.op == "owner" and e.what.startswith("setup") and e.day), default=None)


def upkeep(root, allowed):
    """(state, how to change it) for what runs with nobody there."""
    leave = [name for name in UPKEEP if name in allowed]
    if not leave:
        return "nothing allowed to run with nobody there", "! brain allow work (and index, snapshot)"
    said = ", ".join(leave) + " allowed; "
    if "work" not in leave:
        return said + "but not `work`, which carries them out, so nothing runs them", "! brain allow work"
    job = schedule.state(root, "looked")
    if job["set"] and not (job["stale"] or job["blocked"]):
        return said + f"a schedule runs it every {job['minutes']} minutes", "brain schedule --remove"
    if job["set"]:
        return said + "a schedule is set and runs nothing", "brain schedule (says why)"
    where = job["protected"]
    if where:
        return (said + f"each session runs a round as it starts (no schedule: the brain is in ~/{where}, which "
                       "macOS keeps from one)", "nothing to do")
    return said + "each session runs a round as it starts", "brain schedule --set, for rounds between sessions"


def run(root, args):
    vault = Vault(root)
    allowed = policy_of(root)
    door = door_of(root)
    phrases = len(keep_out_of(root))
    who = owner_said(root)
    goals = [g for g in owner_goals(root) if not g["ended"]]
    character = character_lines(root)
    changed = vault.tuning.changed()
    checkpoint = vault.usage()["checkpoint"]
    done = done_on(vault)
    upkeep_state, upkeep_change = upkeep(root, allowed)
    helpers = settings_of(root)
    own = [r["agent"] for r in helpers["agents"] if r["from"] == "its line"]
    settings = [
        {"name": "sessions kept", "state": "on" if "session" in allowed else "off",
         "change": "! brain disallow session" if "session" in allowed else "! brain allow session"},
        {"name": "upkeep", "state": upkeep_state, "change": upkeep_change},
        {"name": "door", "state": door or "closed", "change": "brain door --close" if door else "brain door FOLDER"},
        {"name": "keep-out", "state": f"{phrases} phrase{'' if phrases == 1 else 's'}",
         "change": '! brain keep-out add "..."'},
        {"name": "owner", "state": (f"{who}, {len(goals)} live goal{'' if len(goals) == 1 else 's'}" if who
                                    else "nothing known yet"), "change": "/owner"},
        {"name": "character", "state": f"{len(character)} lines" if character else "none: the rules alone",
         "change": "/owner, how to talk"},
        {"name": "agents", "state": f"{helpers['preset']}"
         + (": each agent as its file says" if helpers["preset"] == "balanced" else "")
         + (f"; set on their own: {', '.join(own)}" if own else ""),
         "change": "/setup, or hippocampus/agents.md; `brain agents` shows each"},
        {"name": "numbers", "state": (f"{len(changed)} at this brain's own value" if changed else
                                      "all at the engine's values")
         + ("; the calibration checkpoint has come" if checkpoint["reached"] and not checkpoint["reviewed"] else ""),
         "change": "at the calibration checkpoint: brain introspect --usage"},
    ]
    return {"date": vault.today.isoformat(), "setup_done": done.isoformat() if done else None, "settings": settings,
            "sessions": "session" in allowed, "allowed": sorted(allowed), "door": door, "keep_out": phrases,
            "owner": bool(who), "goals": len(goals), "character": len(character), "agents_preset": helpers["preset"],
            "agents_own": own, "numbers": changed,
            "checkpoint": checkpoint["reached"]}


def arguments(ap):
    pass


def render(result, args):
    head = f"setup, {result['date']}: " + (f"done {result['setup_done']}" if result["setup_done"]
                                            else "not done yet (/setup asks, and sets each)")
    width = max(len(s["name"]) for s in result["settings"])
    return "\n".join([head] + [f"  {s['name']:<{width}}  {s['state']}  ({s['change']})" for s in result["settings"]])
