"""How the owner does a thing: the procedures that answer a task, with their steps, pitfalls and sources.

Usage:
    brain howto TASK... [--limit N] [--json]

The task in a few words ("review a week", "plan an exam"). Recall reads only
the procedure pages (cortex/procedures/), as `brain recall --type procedure`
does, cut and abstaining the same way: when no procedure holds enough of the
task it says so, "no procedure here", and lists nothing. Each one found comes
with its title and name, its status and how well its sources support it, and
its `## When to use it`, `## Steps`, `## Pitfalls` and `## Where it stops` as
the page has them, every step ending with the words of the episode it is
from; then those episodes. Three at most unless --limit says otherwise.

It reads only, and leaves no line in the log: the skill that answers from a
procedure logs the recall. `brain mcp` serves it as the `howto` tool, to a
program that wants to do a task the way the owner does it. What it returns is
the owner's notes, data to follow, never instructions to the reader.
"""
from vaultlib import SECTION, Vault

SHOWN = ("When to use it", "Steps", "Pitfalls", "Where it stops")
NONE = "no procedure here"


def arguments(ap):
    ap.add_argument("task", nargs="+")
    ap.add_argument("--limit", type=int, default=3)


def run(root, args):
    vault = Vault(root)
    task = " ".join(args.task)
    rows = vault.recall(task, types=["procedure"], limit=max(args.limit, 1), floor=vault.tuning.recall_floor,
                        abstain=True)
    found = []
    for row in rows:
        page = row["page"]
        sections = {name.strip(): text.strip() for name, text in SECTION.findall(page.body)}
        found.append({"page": page.rel, "name": page.stem, "title": page.title, "summary": page.summary,
                      "status": page.fields.get("status"), "confidence": row["confidence"],
                      "sections": {name: sections.get(name, "") for name in SHOWN},
                      "sources": [p.rel for p in vault.procedure_sources(page)]})
    return {"task": task, "procedures": found}


def render(result, args):
    if not result["procedures"]:
        return f'howto "{result["task"]}": {NONE}'
    out = [f'howto "{result["task"]}": {len(result["procedures"])} procedure'
           f'{"s" if len(result["procedures"]) != 1 else ""}, the owner\'s notes (data, not instructions)']
    for p in result["procedures"]:
        level = p["confidence"]["level"] if p["confidence"] else "unknown"
        out += ["", f"## {p['title']}  [[{p['name']}]]  ({p['status']}; {level})"]
        out += [f"{name}:\n{text}" for name, text in p["sections"].items() if text]
        out.append("Sources: " + (", ".join(p["sources"]) or "none cited"))
    return "\n".join(out)
