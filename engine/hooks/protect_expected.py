#!/usr/bin/env python3
"""PreToolUse: once a decision is made, what the owner expected is never rewritten.

A decision page records `## Expected` before the outcome is known; the gap
between that and `## Outcome` is the only thing /decide learns from. This hook
blocks a Write or Edit that would change a non-empty `## Expected` on a page
whose status on disk is `decided` or `reviewed`. Filling in an empty section is
allowed. So is nothing that takes the status back from `decided` or `reviewed`:
reopening the page would unfreeze the section.

A spec (cortex/specs/) is held the same way once it is approved: its `## Criteria`
are what the work was agreed against, so they are never rewritten. Its status is
never changed by hand: only the owner's `brain approve spec` makes a draft
approved (a new spec is written as a draft), and marks superseded the spec the
approved one replaces. A changed spec is a new spec page that supersedes it. Shell edits are not seen; `brain
check` cannot see history either, so this wall is the check. Needs nothing but
the standard library and shared.py beside it, like protect_senses: no import
of the engine's to break. Runs on its own, or as one of gate.py's walls.
"""
import os
import re

import shared
from shared import expected_of, status_of

DECISIONS = os.path.join("cortex", "decisions", "")
FROZEN = ("decided", "reviewed")
SPECS = os.path.join("cortex", "specs", "")
SPEC_FROZEN = ("approved", "superseded")
CRITERIA = re.compile(r"^## Criteria[ \t]*\n(.*?)(?=^## |\Z)", re.S | re.M)


def criteria_of(text):
    """A spec's `## Criteria`, with its white space folded: what is frozen once it is approved."""
    m = CRITERIA.search(text)
    return " ".join(m.group(1).split()) if m else ""


def spec_check(rel, before, left):
    """The wall for a spec: a Verdict when the call would approve or supersede it (the owner's `brain approve`),
    rewrite approved criteria, or take an approved spec back."""
    status = status_of(before) if before is not None else None
    if status not in SPEC_FROZEN:
        if status_of(left) in SPEC_FROZEN:
            return refuse(f"Blocked: {rel} would be {status_of(left)}; a spec is approved only by the owner, with "
                          "`brain approve spec <name>` (which also marks the spec it supersedes superseded). Leave it "
                          "draft and ask them in a question box naming that command.")
        return None
    if status_of(left) != status:
        return refuse(f"Blocked: {rel} is {status}, and only the owner changes that: an approved spec is never taken "
                      "back to draft, and it becomes superseded when the owner approves the new spec that says "
                      "`(supersedes:: [[this-spec]])` (`brain approve spec <new>`). Draft the new spec instead.")
    if criteria_of(before) and criteria_of(left) != criteria_of(before):
        return refuse(f"Blocked: {rel} is {status}, and its ## Criteria are what the work was agreed against. They "
                      "are never rewritten: write the change as a new spec that supersedes this one.")
    return None


def refuse(message):
    return shared.block("protect_expected", "expected", message)


def check(data):
    """The wall: a Verdict when the call would rewrite a frozen `## Expected`, or reopen the decision that froze it."""
    tool, args = data.get("tool_name", ""), data.get("tool_input", {}) or {}
    path = args.get("file_path", "")
    full, rel = shared.full_path(path), shared.from_root(path)
    # macOS and Windows file systems are case-insensitive: Cortex/Decisions/ is cortex/decisions/.
    if tool not in shared.WRITES or not shared.fold(rel).startswith((shared.fold(DECISIONS), shared.fold(SPECS))):
        return None
    if not os.path.isfile(full):
        if shared.fold(rel).startswith(shared.fold(SPECS)):  # a new spec starts as a draft
            return spec_check(rel, None, shared.text_after(tool, args, ""))
        return None
    with open(full, encoding="utf-8", errors="replace") as fh:
        before = fh.read()
    if shared.fold(rel).startswith(shared.fold(SPECS)):
        return spec_check(rel, before, shared.text_after(tool, args, before))
    status = status_of(before)
    if status not in FROZEN:
        return None
    left = shared.text_after(tool, args, before)
    if status_of(left) not in FROZEN:
        return refuse(f"Blocked: {rel} is {status}; a decision is never reopened, since that would unfreeze "
                      "its ## Expected. Record a change of mind as a new decision that links this one.")
    was = expected_of(before)
    if was and expected_of(left) != was:
        return refuse(f"Blocked: {rel} is {status}, and its ## Expected was written before the outcome was "
                      "known. It is never rewritten; put what you learned under ## Outcome or ## Lessons.")
    return None


if __name__ == "__main__":
    shared.main(("protect_expected", check))
