"""A line under one heading of a page only the owner writes: added or taken out, the page made from its template.

The engine's own helper for `brain allow` and `brain keep-out` (lib/allow.py, lib/keepout.py), which the owner
runs, typed with `!` in the prompt. The wall (hooks/protect_policy.py) refuses both to a session.
"""
import os
import re

from files import write_whole

TEMPLATES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "templates", "brain")


def page_text(root, rel):
    """The page as it is, or the template's when the brain has none yet (every owner page has one)."""
    path = os.path.join(root, rel)
    with open(path if os.path.exists(path) else os.path.join(TEMPLATES, rel), encoding="utf-8", errors="replace") as fh:
        return fh.read()


def section_of(text, heading):
    return re.search(rf"^## {re.escape(heading)}[ \t]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)


def with_line(text, heading, line):
    """`text` with `line` the last item under `## heading`, the heading added at the end when it is not there."""
    if section_of(text, heading) is None:
        text = text.rstrip("\n") + f"\n\n## {heading}\n"
    m = section_of(text, heading)
    body = m.group(1).rstrip("\n")
    body = (body + "\n" if body.strip() else "\n") + line + "\n" + ("\n" if m.end(1) < len(text) else "")
    return text[:m.start(1)] + body + text[m.end(1):]


def without(text, heading, drop):
    """`text` with each line under `## heading` that `drop(line)` holds for taken out. The callers take out only a
    line they found there, so the heading is there."""
    m = section_of(text, heading)
    kept = [line for line in m.group(1).split("\n") if not drop(line)]
    return text[:m.start(1)] + "\n".join(kept) + text[m.end(1):]


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    write_whole(path, text)
