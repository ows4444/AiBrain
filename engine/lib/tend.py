"""What needs the owner, in one read-only digest.

Usage:
    brain tend --check [--notify] [--json]

Everything the brain is waiting on, on one screen: input not encoded and notes
in inbox/, episodes and decisions awaiting sleep, new input that says the
opposite of a page, runs the critic judged fail that nothing has closed since,
pages due for rehearsal, reminders whose date has come
(one the brain carries out itself says its action and where it stands), the
ones among those that wait for the owner's yes with the name each goes by,
decisions to review or to revisit, goals past their date or slipping, the
questions asked and not answered (`brain introspect --gaps`), the weekly
review (`/reflect save`) once it is due and something new came in since, the
numbers the last `brain eval` on the brain's own questions put below its
baseline, and the concepts a live goal or project depends on that still rest
on one source (`emerging`), and the plans that have stalled (`brain next`: no
step of a project's `## Plan` closed for stall_days). A note left in inbox/ longer than inbox_wait_days
shows how many days it has waited (`inbox_waited` in the JSON). A line is printed
only when there is something on it, with how many and the first five; when
nothing needs the owner it says so in one line, which is what a scheduled run
then sends. `needs` in the JSON is how many of the lists hold anything.

What the record gives most to feel about comes first (`brain feel`): a goal
ten days past its date before an input not yet encoded. Such a line ends with
the feeling, how strong it is and its cause, in brackets; `felt` in the JSON
has it for each list. The lists are the same and all of them are printed: a
feeling moves the order and hides nothing. A line nothing is felt about keeps
its place among the others like it, after the ones something is.

It reads and never writes: no page, no log line, no index. So it is safe to
run unattended: on a schedule (`brain schedule`), by cron, or by another program. Encoding and
consolidating what it lists is `/tend`, the skill, and that is started by the
owner; rehearsal is theirs alone. Without --check there is nothing to run:
this command has no form that writes.

--notify also puts what waits on the screen, for a run nobody is watching
(`brain schedule` sets one): a notification through `osascript` on macOS, or
`notify-send` where there is one. Each thing is said once a day. The day's
first run says everything that waits in one line, in the digest's order, so
what is felt most is named first; a later run says only a
reminder that has come due since, which is what a reminder with a time of day
needs. What was said today is kept in .cache/notified.json, which is not the
brain's record: lose it and the day's line is said once more.
"""
import json
import os
import shutil
import subprocess

from files import write_whole
from names import some
from refusal import Refused
from vaultlib import EVAL_LAST, Vault, inbox_notes

SHOWN = 5  # names printed on a line; --json has them all
NOTIFIED = os.path.join(".cache", "notified.json")  # what --notify has said today


def digest(vault):
    """Every list of what is waiting, as paths and plain rows, and `needs`: how many of them hold anything."""
    queue = vault.unconsolidated()
    goals = vault.goal_report()
    found = {
        "date": vault.today.isoformat(),
        "senses": vault.unencoded(),
        "inbox": inbox_notes(vault.root),
        "sleep": [p.rel for p in queue],
        "contradictions": [{"episode": a.rel, "page": b.rel} for a, b in vault.contradiction_queue()],
        "judged": vault.failed_runs(),
        "rehearse": [p.rel for p in vault.due_for_rehearsal()],
        "reminders": [dict({"text": i["text"], "when": i["when"]},
                           **({"do": i["do"], "state": i["stands"]["state"]} if i["stands"] else {}),
                           **({"for": i["hand"]} if i["hand"] else {}))
                      for i in vault.due_intentions()],
        "review": [{"page": p.rel, "review": p.fields["review"]} for p in vault.decisions_due()],
        "revisit": [d["page"] for d in vault.decision_report() if d["triggered"]],
        "proposals": vault.proposals(),
        "late": [{"goal": g["goal"], "state": g["state"], "due": g["due"]} for g in goals
                 if g["state"] in ("past-due", "stale")],
        "at_risk": [{"goal": g["goal"], "days_left": g["days_left"]} for g in goals if g["at_risk"]],
        "gaps": [{"words": g["words"], "asked": g["asked"], "last": g["last"]} for g in vault.unanswered()],
        "reflect": [due] if (due := vault.review_due()) else [],
        "eval": eval_fell(vault.root),
        "thin": [{"page": p.rel, "serves": names} for p, names in vault.thin_purpose()],
        "stalled": [{"project": p["project"], "step": p["next"]["id"], "text": p["next"]["text"], "days": p["days"]}
                    for p in vault.plan_report() if p["stalled"]],
    }
    found["needs"] = sum(1 for key, value in found.items() if key != "date" and value)
    found["inbox_waited"] = [{"note": note, "days": days} for note, days in vault.inbox_waited()]  # ages on a list above
    found["felt"] = felt_about(vault, found)
    return found


def eval_fell(root):
    """The numbers the last `brain eval` on this brain's own questions put below its baseline, each with that run.

    Read from the note eval leaves (EVAL_LAST); none when there is no note, it cannot be read, or nothing fell.
    """
    try:
        with open(os.path.join(root, EVAL_LAST), encoding="utf-8") as fh:
            note = json.load(fh)
        fell = note["fell"]
        run = {"date": note["date"], "questions": note["questions"], "changed": note["changed"]}
    except (OSError, ValueError, KeyError, TypeError):
        return []
    return [dict(f, **run) for f in fell if isinstance(f, dict)]


def felt_about(vault, d):
    """{list: {feeling, intensity, target, why}}: for each list of the digest, what is felt most toward something on it.

    Of the feelings that ask for something to be done; satisfaction asks for nothing. A
    list nothing is felt about is not in it.
    """
    felt = vault.calling()
    stands_for = {"contradictions": [("page", c["page"]) for c in d["contradictions"]],
                  "rehearse": [("page", rel) for rel in d["rehearse"]],
                  "reminders": [("reminder", r["text"]) for r in d["reminders"]],
                  "review": [("page", r["page"]) for r in d["review"]],
                  "revisit": [("page", rel) for rel in d["revisit"]],
                  "late": [("goal", g["goal"]) for g in d["late"]],
                  "at_risk": [("goal", g["goal"]) for g in d["at_risk"]],
                  "gaps": [("gap", ", ".join(g["words"])) for g in d["gaps"]]}
    out = {}
    for key, targets in stands_for.items():
        rows = [felt[t] for t in targets if t in felt]
        if rows:
            top = max(rows, key=lambda r: r["intensity"])
            out[key] = {"feeling": top["feeling"], "intensity": top["intensity"], "target": top["target"],
                        "why": top["causes"][0]["why"]}
    return out


def announcements(root, d):
    """The lines to put on the screen for the digest `d`, each thing that waits said once a day.

    The first run of a day gives one line for everything (none when nothing waits); a
    later one gives a line for each reminder that has come due since. What has been said
    is written to .cache/notified.json before the lines are returned.
    """
    path = os.path.join(root, NOTIFIED)
    try:
        with open(path, encoding="utf-8") as fh:
            said = json.load(fh)
    except (OSError, ValueError):
        said = {}
    due = [r["text"] for r in d["reminders"]]
    if said.get("date") != d["date"]:
        said = {"date": d["date"], "shown": []}
        lines = [", ".join(f"{label} {len(rows)}" for _, label, rows, _ in waiting_lines(d) if rows)] if d["needs"] else []
    else:
        lines = [f"Reminder: {text}" for text in due if text not in said["shown"]]
    said["shown"] = sorted(set(said["shown"]) | set(due))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    write_whole(path, json.dumps(said))
    return lines


def show(line, title="brain"):
    """Put one line on the screen; False where this machine has no way to (neither osascript nor notify-send)."""
    if shutil.which("osascript"):
        quoted = line.replace("\\", "\\\\").replace('"', '\\"')  # inside an AppleScript string
        command = ["osascript", "-e", f'display notification "{quoted}" with title "{title}"']
    elif shutil.which("notify-send"):
        command = ["notify-send", title, line]
    else:
        return False
    return subprocess.run(command, capture_output=True, text=True).returncode == 0


def arguments(ap):
    ap.add_argument("--check", action="store_true", help="the read-only digest; the only form there is")
    ap.add_argument("--notify", action="store_true", help="also put what waits on the screen, each thing once a day")


def run(root, args):
    if not args.check:
        raise Refused("brain tend: give --check for the read-only digest of what needs you. Encoding and "
                      "consolidating what is waiting is the /tend skill, started by the owner")
    found = digest(Vault(root))
    found["notified"] = [line for line in announcements(root, found) if show(line)] if args.notify else []
    return found


def waiting_lines(d):
    """(key, label, rows, hint) for each list of the digest, in the order they are printed: the most felt first."""
    return tuple(sorted(lines_in_turn(d), key=lambda line: -d["felt"].get(line[0], {}).get("intensity", 0)))


def lines_in_turn(d):
    """The lists in the order the work goes: what came in, what sleep owes, what is the owner's, what was asked."""
    return (
        ("senses", "not encoded", d["senses"], "/ingest, or /tend"),
        ("inbox", "in the inbox", inbox_said(d), "/ingest moves them into senses/"
         + ("; days: how long one has waited" if d["inbox_waited"] else "")),
        ("sleep", "awaiting sleep", d["sleep"], "/sleep, or /tend"),
        ("contradictions", "contradictions", [f"{c['episode']} against {c['page']}" for c in d["contradictions"]],
         "/sleep records both sides"),
        ("judged", "runs judged fail", [f"{r['run']} ({r['verdict']})" for r in d["judged"]],
         "fix the critic's defects and judge again, or /rollback"),
        ("rehearse", "due to rehearse", d["rehearse"], "/rehearse: yours alone"),
        ("reminders", "reminders due", [f"{r['text']} ({r['when']}" + (f"; do {r['do']}: {r['state']}" if "do" in r else "")
                                        + (f"; for {r['for']}, not reported on" if "for" in r else "") + ")"
                                        for r in d["reminders"]], ""),
        ("proposals", "wait for a yes", [f"{p['text']} (do {p['do']}; yes {p['yes']})" for p in d["proposals"]],
         "yours alone: `- <yes> <today>` under `## Once` in hippocampus/policy.md runs one once"),
        ("review", "to review", [f"{r['page']} ({r['review']})" for r in d["review"]], "/review-decision"),
        ("revisit", "to revisit", d["revisit"], "the event the decision named has come"),
        ("late", "goals past date", [f"{g['goal']} ({g['due']})" for g in d["late"]], "close, re-date or drop"),
        ("at_risk", "goals at risk", [f"{g['goal']} ({g['days_left']} days left)" for g in d["at_risk"]],
         "nothing done toward them lately"),
        ("gaps", "not answered", [f"{', '.join(g['words'])} ({g['asked']}x)" for g in d["gaps"]],
         "brain introspect --gaps"),
        ("reflect", "weekly review", [review_said(r) for r in d["reflect"]], "/reflect save"),
        ("eval", "eval fell", [f"{f['set']} {f['mode']} {f['number']} {f['was']} to {f['now']}" for f in d["eval"]],
         eval_hint(d["eval"])),
        ("stalled", "plans stalled", [f"{p['project']}: {'^' + p['step'] if p['step'] else p['text']} ({p['days']} day{'' if p['days'] == 1 else 's'})"
                                       for p in d["stalled"]], "brain next: close a step, or change the plan"),
        ("thin", "goal on 1 source", [f"{t['page']} (for {'; '.join(t['serves'])})" for t in d["thin"]],
         "emerging concepts: a second source firms one up; until then an answer says it rests on one"),
    )


def inbox_said(d):
    """The notes in the inbox, each that has waited too long with its age: `a.md (3 days)`."""
    waited = {w["note"]: w["days"] for w in d["inbox_waited"]}
    return [f"{note} ({waited[note]} days)" if note in waited else note for note in d["inbox"]]


def eval_hint(fell):
    """What the eval line asks of the owner: which run said so, and whether the pages changed since the baseline."""
    if not fell:
        return ""
    run = fell[0]
    hint = f"brain eval on {run['date']}, {run['questions']}, against its baseline"
    if run["changed"]:
        return hint + "; the pages changed since the baseline, so it may be them: save a new baseline if so"
    return hint + "; the engine answers these questions worse: find the change"


def review_said(due):
    """`last 2026-12-01, 15 days ago; 4 new since`, or `none saved yet; 4 new` for a brain that never saved one."""
    if due["last"] is None:
        return f"none saved yet; {due['new']} new"
    return f"last {due['last']}, {due['days']} days ago; {due['new']} new since"


def render(d, args):
    if not d["needs"]:
        return f"tend check, {d['date']}: nothing needs you"
    out = [f"tend check, {d['date']}: waiting on you" + (", what is felt most first" if d["felt"] else "")]
    out += [f"  {label:<16}{len(d[key]):>3}: {some(rows, SHOWN)}" + (f"  ({hint})" if hint else "") + felt_said(d["felt"].get(key))
            for key, label, rows, hint in waiting_lines(d) if d[key]]
    return "\n".join(out)


def felt_said(felt):
    """`  [worry 0.81: Move, 10 days past its date]` after a line something is felt about; "" after any other."""
    if not felt:
        return ""
    name = os.path.splitext(os.path.basename(felt["target"]))[0]  # a page by its file name; any other target is its words
    return f"  [{felt['feeling']} {felt['intensity']:.2f}: {name}, {felt['why']}]"
