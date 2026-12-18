"""The record of every note that arrived in inbox/, from the moment it arrived: so none can go without a trace.

A note waits in inbox/ until /ingest moves it into senses/, where its fingerprint keeps it. Until
then nothing held it: a note could be written by the session hook, counted by the briefing, and be
gone before anyone filed it, leaving nothing to say it was ever there. So each note is recorded as
it lands, one line in hippocampus/arrivals.md:

    2026-12-18 11:36 3f9a...c2 inbox/session-2026-12-18-f9ac9b39.md from session

by whatever put it there: the SessionEnd hook (`session`), `brain capture` (`capture`), the door
(`door`), and `brain fingerprint` for a note the owner dropped in by hand (`found`). A note is still
where it should be while it is in inbox/ under its name, or its text is an input in senses/ (where
/ingest moved it), or the owner had it forgotten. `vanished` lists every other one, and `brain check`
and `brain verify` say so. The page is append-only, like the fingerprints.
"""
import hashlib
import os
import re

from vaultlib import clock, inbox_notes

ARRIVALS = os.path.join("hippocampus", "arrivals.md")
HEADER = """---
title: Arrivals
type: arrivals
---

# Arrivals

Every note that arrived in `inbox/`, one line each, as it arrived:
`YYYY-MM-DD HH:MM <sha256> inbox/<name> from <session|capture|door|found>`. Written only by the brain;
`brain check` lists a note that arrived and is neither in inbox/ nor an input in senses/. Append only;
never edit a previous line.
"""
LINE = re.compile(r"^(\d{4}-\d{2}-\d{2}) (\d\d:\d\d) ([0-9a-f]{64}) (inbox/\S.*?) from (session|capture|door|found)$")


def digest(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def read(root):
    """[{day, time, sha, path, source}] for each line of the record, oldest first."""
    path = os.path.join(root, ARRIVALS)
    if not os.path.isfile(path):
        return []
    out = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = LINE.match(line.rstrip("\n"))
            if m:
                out.append(dict(zip(("day", "time", "sha", "path", "source"), m.groups())))
    return out


def record(root, rels, source):
    """Record each note (a path from the brain's root) not recorded yet as it is now; the paths recorded.

    Never raises: a record that cannot be written must not stop a note from being kept."""
    try:
        known = {(a["path"], a["sha"]) for a in read(root)}
        now = clock()
        lines = []
        for rel in rels:
            rel = rel.replace(os.sep, "/")
            full = os.path.join(root, rel)
            if not os.path.isfile(full):
                continue
            sha = digest(full)
            if (rel, sha) in known:
                continue
            known.add((rel, sha))
            lines.append(f"{now.date().isoformat()} {now.strftime('%H:%M')} {sha} {rel} from {source}")
        if lines:
            path = os.path.join(root, ARRIVALS)
            exists = os.path.exists(path)
            with open(path, "a+", encoding="utf-8") as fh:
                fh.seek(0)
                text = fh.read()
                lead = "" if not text or text.endswith("\n") else "\n"
                fh.write((HEADER if not exists else lead) + "".join(line + "\n" for line in lines))
        return [line.split(" ", 4)[3] for line in lines]
    except OSError:
        return []


def found(root):
    """Record the notes in inbox/ that no line has yet (dropped in by hand, or before this record was kept)."""
    return record(root, [f"inbox/{name}" for name in inbox_notes(root)], "found")


def vanished(root, landed, gone_text):
    """[{path, day, time, source}] for each note that arrived and is gone: not in inbox/ as it arrived or as it was
    rewritten since, not an input in senses/, not forgotten. The newest arrival of a path is the one asked about.

    `landed` is the sha256 of every input in senses/ and every one fingerprinted, `gone_text` of every one the
    owner had forgotten (fingerprint.landed gives both): this module reads no fingerprint itself, since
    `brain fingerprint` records arrivals through it."""
    arrived = {}
    for a in read(root):
        arrived.setdefault(a["path"], []).append(a)
    if not arrived:
        return []
    out = []
    for path, lines in sorted(arrived.items()):
        if os.path.isfile(os.path.join(root, path)):
            continue
        if any(a["sha"] in landed or a["sha"] in gone_text for a in lines):
            continue
        last = lines[-1]
        out.append({"path": path, "day": last["day"], "time": last["time"], "source": last["source"]})
    return out
