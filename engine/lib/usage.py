"""Whether Claude uses this brain: the numbers, from what is already on disk.

Usage:
    brain usage [--since FROM] [--until TO] [--config DIR] [--json]

FROM and TO are YYYY-MM-DD or YYYY-MM, as `brain since` takes them; FROM
defaults to seven days before today, TO to today. DIR is Claude Code's config
folder: $CLAUDE_CONFIG_DIR, else ~/.claude.

From the session transcripts Claude Code keeps under DIR/projects/, for
each project and in all:

    sessions        sessions with a prompt in the period, and of those the
                    ones that read the brain and the ones that wrote a note
                    into Claude Code's own memory
    questions       prompts that read as questions; checked: those whose turn
                    ran `brain recall` or `brain search`, or the same tools of
                    the brain's MCP server, before its answer
    answers         turns that ended in words; cited: those whose answer
                    names a page as [[page]] or by its path in cortex/

A transcript cannot say which questions were about the owner, so every
question is counted. From the rest:

    memory          notes in Claude Code's own memory (DIR/projects/*/memory/,
                    MEMORY.md aside), and how many changed in the period
    recalls         recall lines in this brain's log in the period
    not covered     the gaps still open: questions the log shows no page answered
    prompt recall   prompts the hook judged, and those it gave pages to
                    (.cache/prompt-recall.log; only when BRAIN_PROMPT_RECALL=1)
    growth          pages made in the period, and how many were episodes

Reads only; nothing leaves the machine. The transcript format is Claude
Code's own and may change: a file that cannot be read is named under
`unread`, and the rest is counted.
"""
import datetime
import glob
import json
import os
import re
from collections import Counter

from refusal import Refused
from session import config_home, owner_text
from timeline import MONTH, bounds, timeline
from vaultlib import Vault
from vault_model import QUESTION

DAYS = 7  # the period when no FROM is given
# The engine's own two ways to find pages, in the shell and as tools of its MCP server. hooks/check_recall.py
# holds the same two; a wall must not import the library, so the copies stay, and tests/test_usage.py holds them equal.
BRAIN_READ = re.compile(r"(?:^|[\s;&|(/])brain\s+(?:recall|search)\b")
MCP_READ = re.compile(r"mcp__.*brain.*__(?:recall|search)", re.I)
CITED = re.compile(r"\[\[[^\]\n]+\]\]|(?:cortex|dormant)/[^\s\"'`()\[\]<>]+?\.md")
MEMORY_NOTE = re.compile(r"/projects/[^/]+/memory/(?!MEMORY\.md$)[^/]+\.md$")
WRITES = ("Write", "Edit", "MultiEdit")
PROMPT_RECALL = os.path.join(".cache", "prompt-recall.log")
PROMPT_LINE = re.compile(r"^(\d{4}-\d{2}-\d{2}) \d{2}:\d{2} (\d+) ")
COUNTS = ("sessions", "read_brain", "wrote_memory", "prompts", "questions", "checked", "answers", "cited")


def blocks(entry):
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []


def reads_brain(name, args):
    return (name == "Bash" and bool(BRAIN_READ.search(str(args.get("command", ""))))) or bool(
        MCP_READ.fullmatch(str(name)))


def turns(path):
    """[{day, question, read, answer, memory}] for each prompt the owner typed in one transcript, oldest first.

    A turn runs from a prompt to the next. Its answer is the assistant's words after its last tool call; it
    read the brain when it called recall or search, which then came before that answer.
    """
    out = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if not isinstance(entry, dict) or entry.get("isSidechain"):
                continue
            text = owner_text(entry)
            if text:
                out.append({"day": str(entry.get("timestamp", ""))[:10], "question": bool(QUESTION.search(text)),
                            "read": False, "answer": "", "memory": False})
            elif out and entry.get("type") == "assistant":
                turn = out[-1]
                for b in blocks(entry):
                    if b.get("type") == "tool_use":
                        name, args = b.get("name"), b.get("input") or {}
                        turn["answer"] = ""  # the words before a call are not the answer
                        turn["read"] = turn["read"] or reads_brain(name, args)
                        turn["memory"] = turn["memory"] or (name in WRITES and bool(MEMORY_NOTE.search(
                            str(args.get("file_path", "")).replace(os.sep, "/"))))
                    elif b.get("type") == "text":
                        turn["answer"] += b.get("text", "")
    return out


def tally(found, start, end):
    """The counts of one project's transcripts ({path: turns}), for the turns in the period."""
    counts = Counter()
    for kept in found.values():
        kept = [t for t in kept if start.isoformat() <= t["day"] <= end.isoformat()]
        if not kept:
            continue
        counts["sessions"] += 1
        counts["read_brain"] += any(t["read"] for t in kept)
        counts["wrote_memory"] += any(t["memory"] for t in kept)
        for t in kept:
            answered = bool(t["answer"].strip())
            counts["prompts"] += 1
            counts["questions"] += t["question"]
            counts["checked"] += t["question"] and t["read"]
            counts["answers"] += answered
            counts["cited"] += answered and bool(CITED.search(t["answer"]))
    return {key: counts[key] for key in COUNTS}


def transcripts(home):
    """({project: {path: turns}}, [paths that could not be read]) for every session kept under home/projects/."""
    projects, unread = {}, []
    for path in sorted(glob.glob(os.path.join(home, "projects", "*", "*.jsonl"))):
        try:
            found = turns(path)
        except OSError:
            unread.append(path)
            continue
        projects.setdefault(os.path.basename(os.path.dirname(path)), {})[path] = found
    return projects, unread


def memory_notes(home, start, end):
    """{total, changed}: Claude Code's own memory notes, and those last changed in the period."""
    notes = [p for p in glob.glob(os.path.join(home, "projects", "*", "memory", "*.md"))
             if os.path.basename(p) != "MEMORY.md"]
    changed = [p for p in notes if start <= datetime.date.fromtimestamp(os.path.getmtime(p)) <= end]
    return {"total": len(notes), "changed": len(changed)}


def prompt_recall(root, start, end):
    """{judged, given}: prompts the prompt-recall hook judged in the period, and those it added pages to."""
    judged = given = 0
    try:
        with open(os.path.join(root, PROMPT_RECALL), encoding="utf-8", errors="replace") as fh:
            for line in fh:
                m = PROMPT_LINE.match(line)
                if m and start.isoformat() <= m.group(1) <= end.isoformat():
                    judged += 1
                    given += int(m.group(2)) > 0
    except OSError:
        pass
    return {"judged": judged, "given": given}


def arguments(ap):
    ap.add_argument("--since")
    ap.add_argument("--until")
    ap.add_argument("--config")


def run(root, args):
    vault = Vault(root)
    try:
        start = bounds(args.since) if args.since else vault.today - datetime.timedelta(days=DAYS)
        end = bounds(args.until, end=True) if args.until else (
            bounds(args.since, end=True) if args.since and MONTH.match(args.since) else vault.today)
    except ValueError as e:
        raise Refused(str(e)) from None
    home = args.config or config_home()
    found, unread = transcripts(home)
    projects = {name: tally(kept, start, end) for name, kept in found.items()}
    projects = {name: c for name, c in projects.items() if c["sessions"]}
    made = timeline(vault, start, end)["created"]
    return {
        "from": start.isoformat(), "until": end.isoformat(), "config": home,
        "all": {key: sum(c[key] for c in projects.values()) for key in COUNTS},
        "projects": projects,
        "memory": memory_notes(home, start, end),
        "recalls": sum(1 for e in vault.events if e.op == "recall" and e.day and start <= e.day <= end),
        "not_covered": len(vault.unanswered()),
        "prompt_recall": prompt_recall(root, start, end),
        "growth": {"pages": sum(len(v) for v in made.values()), "episodes": len(made.get("episode", []))},
        "unread": unread,
    }


def share(part, whole):
    return f"{part} of {whole}" + (f" ({round(100 * part / whole)}%)" if whole else "")


def render(r, args):
    a, home_slug = r["all"], re.sub(r"[^A-Za-z0-9]", "-", os.path.expanduser("~"))
    out = [f"usage {r['from']} .. {r['until']}",
           f"sessions     {a['sessions']}: read the brain in {share(a['read_brain'], a['sessions'])}, "
           f"wrote Claude Code memory in {share(a['wrote_memory'], a['sessions'])}",
           f"checked      {share(a['checked'], a['questions'])} questions ran recall or search first",
           f"cited        {share(a['cited'], a['answers'])} answers named a page",
           f"memory       {r['memory']['total']} Claude Code memory notes, {r['memory']['changed']} changed in the period",
           f"recalls      {r['recalls']} recall lines in the log"
           + (f", {r['recalls'] / a['sessions']:.1f} a session" if a["sessions"] else ""),
           f"not covered  {r['not_covered']} open gaps",
           f"prompt recall  {r['prompt_recall']['given']} of {r['prompt_recall']['judged']} prompts given pages",
           f"growth       {r['growth']['pages']} pages made, {r['growth']['episodes']} of them episodes"]
    if r["projects"]:
        out.append("by project (sessions, questions checked, answers cited)")
        for name, c in sorted(r["projects"].items(), key=lambda kv: -kv[1]["sessions"]):
            shown = name[len(home_slug):].lstrip("-") if name.startswith(home_slug) else name
            out.append(f"  {shown or name}  {c['sessions']}, {c['checked']}/{c['questions']}, {c['cited']}/{c['answers']}")
    out += [f"unread: {path}" for path in r["unread"]]
    return "\n".join(out)
