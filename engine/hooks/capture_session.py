#!/usr/bin/env python3
"""SessionEnd: what the owner typed in a session in the brain, kept as one note in inbox/.

Off until hippocampus/policy.md allows the `session` action (`- session (why, since when)` under
`## Allowed`, a line only the owner writes): until then it does nothing and says nothing. Only a
session that started in the brain's own folder or below it is read; a session anywhere else is
never touched.

It takes from the session's transcript what `brain session` takes: the messages the owner typed
and their slash commands, nothing the assistant wrote, no tool output, no housekeeping command.
A session that says too little (fewer than capture_min_messages messages, or under
capture_min_chars characters) leaves nothing. The note is

    inbox/session-<day of its first message>-<first 8 characters of the session id>.md

with `source: session`, the session's id, the folder it ran in, and `from:` and `upto:` (which of
the session's messages it holds), then the messages, oldest first, each with its time (UTC). The
next /ingest encodes it as any note.

A session ends more than once when it is resumed, and is never saved twice. While its note waits
in inbox/ the note is written again, whole. Once /ingest has moved it into senses/ (under a name
with the day it was swept in front), which is never edited, the messages after its `upto:` go
into a note of their own, `-2`, then `-3`.

A possible credential or one of the owner's keep-out phrases (hippocampus/keep-out.md) in the
messages, and no note is written: one line in the error log (`brain errors`) names the session and
the kind, never the value. `/ingest session` can still take it by hand, read first by the owner.
It never stops a session from ending: whatever breaks is one line in the error log.
"""
import json
import os
import re
import sys

ROOT = os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd())
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import errlog  # noqa: E402
from files import write_whole  # noqa: E402
from secret_scan import scan_text  # noqa: E402
from session import owner_messages, says_enough  # noqa: E402
from vaultlib import clock_day, decide, find_brain, keep_out_hits, keep_out_of, policy_of, tuning_of  # noqa: E402

ACTION = "session"
# A note of a session, by its name: as written into inbox/, or as /ingest swept it into senses/, which puts the
# day it was swept in front (`senses/inbox/2026-10-04-session-2026-10-03-abcd1234.md`).
PART = re.compile(r"(?:^|-)session-\d{4}-\d{2}-\d{2}-(?P<id>[0-9A-Za-z]{1,8})(?:-(?P<n>\d+))?\.md$")
UPTO = re.compile(r"^upto:\s*(\d+)\s*$", re.M)


def parts(root, short):
    """[(n, path, in senses/)] for every note already made of this session, in inbox/ or anywhere in senses/."""
    found = []
    for folder, ingested in (("inbox", False), ("senses", True)):
        for base, _, files in os.walk(os.path.join(root, folder)):
            for name in files:
                m = PART.search(name)
                if m and m.group("id") == short:
                    found.append((int(m.group("n") or 1), os.path.join(base, name), ingested))
    return sorted(found)


def upto(path):
    """How many of the session's messages the note at `path` holds, by its `upto:`; 0 when it does not say."""
    with open(path, encoding="utf-8", errors="replace") as fh:
        m = UPTO.search(fh.read(2000))
    return int(m.group(1)) if m else 0


def day_of(messages):
    """The day of the first message, as its time says; today's when it has none to read."""
    when = messages[0]["when"][:10]
    return when if re.fullmatch(r"\d{4}-\d{2}-\d{2}", when) else clock_day().isoformat()


def note_text(session_id, folder, messages, first):
    """The note: its frontmatter, then each message under its time."""
    head = ["---", "source: session", f"session: {session_id}", f"folder: {folder}", f"from: {first + 1}",
            f"upto: {first + len(messages)}", "---", "",
            f"# Session {day_of(messages)}: what the owner typed", "",
            "Only the owner's own messages, as they typed them; nothing the assistant wrote.", ""]
    return "\n".join(head + [f"[{m['when']}]\n{m['text']}\n" for m in messages])


def capture(root, payload):
    """(the note written or None, why). Writes at most one note; every other way out writes nothing."""
    if not decide(ACTION, policy_of(root))[0]:
        return None, "not allowed"
    transcript, session_id = payload.get("transcript_path") or "", str(payload.get("session_id") or "")
    if not session_id or not os.path.isfile(transcript):
        return None, "no transcript"
    messages = owner_messages(transcript)
    short = re.sub(r"[^0-9A-Za-z]", "", session_id)[:8]
    made = parts(root, short)
    saved = max((upto(path) for _, path, ingested in made if ingested), default=0)
    waiting = next((path for _, path, ingested in made if not ingested), None)
    new = messages[saved:]
    if not says_enough(new, tuning_of(root)):
        return None, "too little"
    folder = os.path.relpath(os.path.realpath(ROOT), os.path.realpath(root)).replace(os.sep, "/")
    text = note_text(session_id, folder, new, saved)
    found = scan_text(text, personal=False)
    if found:
        errlog.note("capture_session", "refused", f"session {short}: a possible credential ({found[0][0]}); "
                    "no note written", root=root)
        return None, "credential"
    hits = keep_out_hits(keep_out_of(root), text)
    if hits:
        errlog.note("capture_session", "refused", f"session {short}: keep-out phrase {hits[0][0]}; no note written",
                    root=root)
        return None, "keep-out"
    if waiting is None:
        number = max((n for n, _, _ in made), default=0) + 1
        name = f"session-{day_of(new)}-{short}" + (f"-{number}" if number > 1 else "") + ".md"
        waiting = os.path.join(root, "inbox", name)
    os.makedirs(os.path.dirname(waiting), exist_ok=True)
    write_whole(waiting, text)
    return waiting, "written"


def main():
    root = find_brain(ROOT)
    if root is None:
        return
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        payload = {}
    capture(root, payload if isinstance(payload, dict) else {})


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001  whatever broke, the session still ends; the error log says what
        errlog.note("capture_session", "error", root=find_brain(ROOT))
