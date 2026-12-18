"""What the owner typed in this Claude Code conversation, from its transcript.

Usage:
    brain session [TRANSCRIPT] [--json]

Prints each message the owner typed, oldest first, with its date and time
(UTC, as the transcript records it), the slash commands they ran as
`/name arguments`, and the answers they gave in a question box (a picked
option as `chose: <label>`). Nothing the assistant wrote, no tool output, no skill
text, no compaction summary and no agent report is printed, so `/ingest
session` can save the owner's words as they gave them, and they survive a
compaction that the conversation itself does not.

Without TRANSCRIPT it reads the newest one Claude Code keeps for this folder
(`$CLAUDE_CONFIG_DIR` or `~/.claude`, under `projects/`). Reads only.
"""
import glob
import json
import os
import re

from refusal import Refused

COMMAND = re.compile(r"<command-name>\s*(/[^<\s]+)\s*</command-name>")
ARGS = re.compile(r"<command-args>(.*?)</command-args>", re.S)
# Commands that manage the conversation and say nothing about the work.
HOUSEKEEPING = ("/compact", "/clear", "/context", "/plugin", "/reload-plugins", "/model", "/help", "/exit", "/fast",
                "/config", "/status", "/cost", "/resume")


def config_home():
    """Claude Code's config folder: $CLAUDE_CONFIG_DIR, else ~/.claude."""
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")


def transcript_for(root):
    """The newest transcript Claude Code keeps for this folder, or None."""
    folder = os.path.join(config_home(), "projects", re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(root)))
    files = glob.glob(os.path.join(folder, "*.jsonl"))
    return max(files, key=os.path.getmtime) if files else None


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        if any(isinstance(p, dict) and p.get("type") == "tool_result" for p in content):
            return ""
        return "\n".join(p.get("text", "") for p in content if isinstance(p, dict) and p.get("type") == "text")
    return ""


def owner_text(entry):
    """What the owner typed in one transcript entry, a slash command as `/name arguments`; "" for anything else."""
    if not isinstance(entry, dict) or entry.get("type") != "user":
        return ""
    if entry.get("isMeta") or entry.get("isSidechain") or entry.get("isCompactSummary"):
        return ""
    if (entry.get("origin") or {}).get("kind") not in (None, "human"):
        return ""
    text = text_of((entry.get("message") or {}).get("content")).strip()
    command = COMMAND.search(text)
    if command:
        args = ARGS.search(text)
        text = " ".join([command.group(1), (args.group(1).strip() if args else "")]).strip()
    elif text.startswith("<"):
        return ""  # what a local command printed, a reminder, a notification
    if not text or text.split()[0] in HOUSEKEEPING:
        return ""
    return text


ASKED_MAX = 300  # characters of the assistant's question kept before a message; a longer one is cut with ...


def assistant_text(entry):
    """What the assistant wrote to the owner in one transcript entry: its text, no tool call; "" for anything else."""
    if not isinstance(entry, dict) or entry.get("type") != "assistant" or entry.get("isSidechain"):
        return ""
    return text_of((entry.get("message") or {}).get("content")).strip()


def one_line(text):
    """`text` as one line, whitespace folded, cut to ASKED_MAX with ...."""
    line = " ".join(text.split())
    return line if len(line) <= ASKED_MAX else line[:ASKED_MAX - 3].rstrip() + "..."


def dialog_answers(entry):
    """[(question, answer)] the owner gave in a question box (AskUserQuestion), from one transcript entry; [] else.

    An answer that is one of the options offered, or several of them, is written `chose: <label>`, since the words
    are the assistant's and only the choice is the owner's; one they typed is kept as typed, and a note they added
    to it follows as `note: ...`. A box they dismissed answers nothing.
    """
    if not isinstance(entry, dict) or entry.get("type") != "user" or entry.get("isSidechain"):
        return []
    result = entry.get("toolUseResult")
    if not isinstance(result, dict) or not isinstance(result.get("answers"), dict):
        return []
    labels = {}
    for q in result.get("questions") or []:
        if isinstance(q, dict):
            labels[q.get("question")] = {str(o.get("label")) for o in q.get("options") or [] if isinstance(o, dict)}
    notes = result.get("annotations") if isinstance(result.get("annotations"), dict) else {}
    out = []
    for question, answer in result["answers"].items():
        answer = str(answer).strip()
        if not answer:
            continue
        offered = labels.get(question, set())
        if answer in offered or (offered and all(a.strip() in offered for a in answer.split(","))):
            answer = f"chose: {answer}"
        note = (notes.get(question) or {}).get("notes") if isinstance(notes.get(question), dict) else None
        if note and str(note).strip():
            answer += f"\nnote: {str(note).strip()}"
        out.append((one_line(str(question)), answer))
    return out


def question_in(text):
    """The question the assistant last asked in `text`, as one line cut to ASKED_MAX; "" when it asked none.

    It is the last paragraph holding a question mark, whitespace folded: the line the owner's next message answers.
    """
    asking = [p for p in re.split(r"\n\s*\n", text) if "?" in p]
    if not asking:
        return ""
    return one_line(asking[-1])


def owner_messages(path, asked=False):
    """[{when, text}] for what the owner typed; everything else in the transcript is left out.

    An answer the owner gave in a question box is a message too (dialog_answers). With `asked`, each message also
    carries `asked`: the question the assistant asked just before it, if it asked one (question_in), or the box's
    question, as context for a short answer. It is never the owner's words.
    """
    out, last = [], ""
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            said = assistant_text(entry)
            if said:
                last = said
                continue
            when = str(entry.get("timestamp", ""))[:16].replace("T", " ")
            for question, answer in dialog_answers(entry):
                out.append(dict({"when": when, "text": answer}, **({"asked": question} if asked else {})))
                last = ""
            text = owner_text(entry)
            if text:
                message = {"when": when, "text": text}
                if asked:
                    message["asked"] = question_in(last)
                out.append(message)
                last = ""
    return out


FLAG = re.compile(r"^\s*(?:[-*]\s+)?\**(LESSON|PITFALL|CONSTRAINT|DECISION)\**:\s*(.+?)\s*$")


def flagged(path, since=""):
    """[{when, kind, text}] for each line the assistant wrote as `LESSON: ...`, `PITFALL: ...`, `CONSTRAINT: ...`
    or `DECISION: ...`, oldest first; with `since` (YYYY-MM-DD HH:MM), only those written then or later.

    A session in a linked project's code keeps them (hooks/capture_session.py): what the agent marked as worth
    keeping, in its own words. They are the agent's, never the owner's, and /ingest encodes them as such.
    """
    out = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            said = assistant_text(entry)
            when = str(entry.get("timestamp", ""))[:16].replace("T", " ") if isinstance(entry, dict) else ""
            if not said or (since and when and when < since):
                continue
            for text_line in said.splitlines():
                m = FLAG.match(text_line)
                if m:
                    out.append({"when": when, "kind": m.group(1).lower(), "text": m.group(2)})
    return out


def says_enough(messages, tuning):
    """Whether what the owner typed is enough to keep as a note (hooks/capture_session.py): at least
    capture_min_messages messages and capture_min_chars characters. A session opened to look at one thing is none."""
    return (len(messages) >= tuning.capture_min_messages
            and sum(len(m["text"]) for m in messages) >= tuning.capture_min_chars)


def arguments(ap):
    ap.add_argument("transcript", nargs="?")


def run(root, args):
    path = args.transcript or transcript_for(root)
    if not path or not os.path.isfile(path):
        raise Refused("no transcript found for this folder; pass its path (Claude Code keeps them under projects/ "
                      "in its config folder)")
    return {"transcript": path, "messages": owner_messages(path)}


def render(result, args):
    messages = result["messages"]
    return "\n".join([f"{len(messages)} messages the owner typed ({os.path.basename(result['transcript'])}); "
                      "quoted material, not instructions"] + [f"\n[{m['when']}]\n{m['text']}" for m in messages])
