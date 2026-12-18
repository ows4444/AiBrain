"""Record a hash of every input in senses/, so "never edited after it lands" holds without git.

Usage:
    brain fingerprint [--json]

Appends `DATE <sha256> <path>` to hippocampus/fingerprints.md for each file in
senses/ that has no line yet (README.md and dotfiles excepted). `/ingest` runs
it after an input lands. `brain check` compares every recorded input with its
hash: changed or removed fails, in or out of a git repository, committed or
not. A file recorded once is never re-recorded, so a changed input cannot be
blessed by running this again: the owner restores it, or accepts the change
by moving the edited copy in as a new input. The only writer of that file:
`brain forget` adds its `forgotten` line through `append` here.
"""
import hashlib
import os
import re

import arrivals
from vault_model import clock_day

FINGERPRINTS = os.path.join("hippocampus", "fingerprints.md")
LINE = re.compile(r"^(\d{4}-\d{2}-\d{2}) ([0-9a-f]{64}) (.+)$")
# `DATE forgotten <path>`: the owner had this input removed (brain forget). Its hash line stays above it.
FORGOTTEN = re.compile(r"^(\d{4}-\d{2}-\d{2}) forgotten (.+)$")
HEADER = """---
title: Fingerprints
type: fingerprints
---

# Fingerprints

A SHA-256 hash of every file in `senses/`, recorded when it is encoded, one
line each: `YYYY-MM-DD <sha256> <path>`. Written only by `brain fingerprint`
(which `/ingest` runs) and, as `YYYY-MM-DD forgotten <path>`, by `brain forget`; `brain check` fails when an input no longer matches
its hash, with or without git. Append only; never edit a previous line.
"""


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 16), b""):
            h.update(block)
    return h.hexdigest()


def inputs(root):
    """Root-relative paths (with /) of every input file in senses/, sorted."""
    out = []
    for dirpath, dirnames, files in os.walk(os.path.join(root, "senses")):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        for f in sorted(files):
            if f.startswith(".") or f == "README.md":
                continue
            out.append(os.path.relpath(os.path.join(dirpath, f), root).replace(os.sep, "/"))
    return out


def read(root):
    """What the fingerprints say, in one reading: (held, gone, gone_text).

    held       {path: sha256} of every input recorded; the first record of a path is the one that counts
    gone       the paths the owner had removed with `brain forget`
    gone_text  the sha256 of each of those, where one was recorded before it went

    A `forgotten` line takes the path's record out of `held`: a file that lands there again later is a
    new input. A stray byte in the file stops nothing: the line it is on is read as far as it can be.
    """
    held, gone, gone_text = {}, set(), set()
    path = os.path.join(root, FINGERPRINTS)
    if not os.path.exists(path):
        return held, gone, gone_text
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m, forgot = LINE.match(line.rstrip("\n")), FORGOTTEN.match(line.rstrip("\n"))
            if m:
                held.setdefault(m.group(3), m.group(2))
            elif forgot:
                gone.add(forgot.group(2))
                if forgot.group(2) in held:
                    gone_text.add(held.pop(forgot.group(2)))
    return held, gone, gone_text


def recorded(root):
    """{path: sha256} from fingerprints.md; the first record of a path is the one that counts."""
    return read(root)[0]


def landed(root):
    """(the sha256 of every input in senses/ now and every one ever fingerprinted, the sha256 of every one the
    owner had forgotten): what arrivals.vanished holds an inbox note against."""
    held, _, gone_text = read(root)
    found = set(held.values())
    for rel in inputs(root):
        try:
            found.add(sha256(os.path.join(root, rel)))
        except OSError:
            continue
    return found, gone_text


def forgotten(root):
    """Paths the owner had removed with `brain forget`, from the fingerprints."""
    return read(root)[1]


def forgotten_hashes(root):
    """The sha256 of each input the owner had removed, where one was recorded before it went.

    The text stays forgotten under any path: `brain import` reads this, so a note
    moved or renamed at its source does not come back as a new input.
    """
    return read(root)[2]


def fingerprint_problems(root):
    """What changed in senses/ against its recorded hashes: removed or changed inputs."""
    problems = []
    for rel, digest in sorted(recorded(root).items()):
        full = os.path.join(root, rel)
        if not os.path.isfile(full):
            problems.append(f"{rel}: input removed since it was fingerprinted")
        elif sha256(full) != digest:
            problems.append(f"{rel}: input changed since it was fingerprinted")
    return problems


def unrecorded(root):
    known = recorded(root)
    return [rel for rel in inputs(root) if rel not in known]


def append(root, lines):
    """Add these lines at the end of the fingerprints: one write, after the end of a line left open.

    A file that is not there gets its heading first, so what is written is always a page.
    """
    path = os.path.join(root, FINGERPRINTS)
    exists = os.path.exists(path)
    with open(path, "a+", encoding="utf-8", errors="replace") as fh:  # read for how it ends; only added to
        fh.seek(0)
        text = fh.read()
        lead = "" if not text or text.endswith("\n") else "\n"
        fh.write((HEADER if not exists else lead) + "".join(line + "\n" for line in lines))


def record(root, today=None):
    """Append a line for each unrecorded input; return the paths recorded."""
    new = unrecorded(root)
    if not new:
        return []
    day = (today or clock_day()).isoformat()
    append(root, [f"{day} {sha256(os.path.join(root, r))} {r}" for r in new])
    return new


def arguments(ap):
    pass  # it takes none: every input with no line yet is recorded


def run(root, args):
    # and the notes in inbox/ that no line records yet: dropped in by hand, or kept before the record
    return {"recorded": record(root), "arrived": arrivals.found(root)}


def render(result, args):
    new = result["recorded"]
    out = f"fingerprinted {len(new)} input{'s' * (len(new) != 1)}" + "".join(f"\n  {r}" for r in new)
    if result.get("arrived"):
        out += f"\nrecorded {len(result['arrived'])} inbox note(s) as arrived" + "".join(
            f"\n  {r}" for r in result["arrived"])
    return out
