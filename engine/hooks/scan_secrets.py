#!/usr/bin/env python3
"""PostToolUse: a credential, or a phrase the owner keeps out, written into the brain is reported at once, never repeated.

Runs on every Write or Edit to a folder `brain check --guard` scans: senses/,
inbox/, cortex/, prefrontal/, hippocampus/, dormant/ and motor/, where a draft
for outside the brain is written. Reports critical findings only (keys, tokens,
private keys, passwords in connection strings): personal data is too common in
real input to stop for, and `brain check --guard` lists it. The file is already
written; the message tells Claude to name the file and kind to the owner, never
the value. Copies made by shell commands are not seen; `brain check --guard` is.

A page written in cortex/, prefrontal/, dormant/ or motor/ is also read for the
phrases of hippocampus/keep-out.md, the owner's list of words no page may hold
(names, clients, an embargo): each is reported by its number on that list and
its line, never by its words. Input in senses/ and inbox/ may hold them.

The patterns are the engine's library (secret_scan, vault_keep_out), loaded only once
the call is known to name a watched file. Runs on its own, or as one of gate.py's walls.
"""
import os
import sys

import shared

# The library's SCANNED, kept here so that a write anywhere else loads nothing: a test holds the two equal.
WATCHED = ("senses", "inbox", "cortex", "prefrontal", "hippocampus", "dormant", "motor")


def check(data):
    """The wall: a Verdict when the file just written holds what looks like a credential."""
    path = (data.get("tool_input", {}) or {}).get("file_path", "")
    full, rel = shared.full_path(path), shared.from_root(path)
    if shared.fold(rel.split(os.sep)[0]) not in WATCHED or not os.path.isfile(full):
        return None
    sys.path.insert(0, shared.LIB)
    from secret_scan import scan_file
    found = scan_file(full, personal=False)
    if found:
        where = ", ".join(f"{kind} on line {n}" for kind, _, n in found[:5])
        return shared.block("scan_secrets", "secret",
                            f"{rel}: possible credential ({where}). Do not quote it anywhere. Tell the owner the file "
                            "and the kind, so they remove it at the source and rotate it; run /guard for the full scan.",
                            detail=f"{rel}: {where}")
    from vault_keep_out import keep_out_file
    kept = keep_out_file(shared.ROOT, full, rel)
    if not kept:
        return None
    where = ", ".join(f"phrase {number} on line {line}" for number, line in kept[:5])
    return shared.block("scan_secrets", "keep-out",
                        f"{rel}: words the owner keeps out of every page ({where} of hippocampus/keep-out.md). Do not "
                        "quote them anywhere. Rewrite the passage by role (a client, a colleague) or take it out, "
                        "then run `brain check --guard`. The list is the owner's: never edit it to pass.",
                        detail=f"{rel}: {where}")


if __name__ == "__main__":
    shared.main(("scan_secrets", check))
