"""The keep-out page: words the owner wants in no page of the brain, and where a page holds one.

hippocampus/keep-out.md lists them, one `- phrase` a line under `## Phrases`:
the names of people and clients, a product under embargo, whatever a source
may say and the brain's own pages must not repeat. The owner writes it and no
one else (hooks/protect_policy.py refuses a write of it), so a run cannot
silence a finding by taking its phrase off the list.

Where a phrase counts: the pages and what leaves the brain, KEEP_OUT_SCOPE
(cortex/, prefrontal/, dormant/, motor/). Not senses/ or inbox/: input as it
arrived, which is never edited. Not hippocampus/: its log, metrics and
fingerprints are append-only, so a hit there could never be fixed, and the
list itself lives there. Neither leaves the brain; `brain export` copies pages.
One part of hippocampus/ does count: `## Gaps` in the index, which is written
by hand, names pages not written yet, and leaves the brain through the MCP
`gaps` tool.

Matching is in any case. A phrase written in ASCII stands as a whole word,
so `budget` is not found in `budgets`: list each form. A phrase with a letter
outside ASCII is found wherever it stands, since a script such as Chinese
writes no space between words. The words of a phrase may be split by any run
of spaces or a line break, as a wrapped paragraph splits them, or by a hyphen
or an underscore, as a file name or a link writes them.

A finding names the file, the line and the phrase's number on the page, never
the phrase, so no report, log line or transcript can carry it. Read by `brain
check --guard` (it fails), `brain export` (it refuses) and the scan_secrets
hook (it reports a page as it is written). It cannot see a synonym or a
paraphrase: that is the owner's to read for.
"""
import os
import re

from vault_model import GAPS, section

# What vaultlib hands on to the commands.
__all__ = ["KEEP_OUT_PATH", "KEEP_OUT_SCOPE", "KEEP_OUT_MIN", "read_keep_out", "keep_out_problems", "keep_out_of",
           "keep_out_hits", "keep_out_file", "keep_out_tree", "in_keep_out_scope"]

KEEP_OUT_PATH = os.path.join("hippocampus", "keep-out.md")
KEEP_OUT_SCOPE = ("cortex", "prefrontal", "dormant", "motor")
INDEX_PATH = "hippocampus/index.md"  # only its `## Gaps` counts: scanned_part
KEEP_OUT_MIN = 3  # characters: a shorter phrase would be found inside half the brain's words
PHRASES = section("Phrases")
ITEM = re.compile(r"^-\s+(.*?)\s*$")
TEXT_LIMIT = 2 * 1024 * 1024  # larger files are skipped, as secret_scan skips them: archives, media


def read_keep_out(text):
    """([(number, phrase)], [problem]) from the page's text: each `- phrase` under `## Phrases`, numbered from 1.

    A line there that is no item, a phrase shorter than KEEP_OUT_MIN and a phrase that repeats an earlier one
    are problems; the problem names the phrase by its number, never by its words. A phrase too short to check
    keeps its number and is left out of the list, so the numbers stay those of the page.
    """
    m = PHRASES.search(text)
    if not m:
        return [], []
    phrases, problems, seen = [], [], {}
    number = 0
    for line in m.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("<!--"):
            continue
        item = ITEM.match(line.strip())
        if not item:
            problems.append(f"a line under ## Phrases is not `- phrase` (after phrase {number})")
            continue
        number += 1
        phrase = " ".join(item.group(1).split())
        if len(phrase) < KEEP_OUT_MIN:
            problems.append(f"phrase {number} is shorter than {KEEP_OUT_MIN} characters, and would be found everywhere")
            continue
        folded = phrase.casefold()
        if folded in seen:
            problems.append(f"phrase {number} repeats phrase {seen[folded]}")
            continue
        seen[folded] = number
        phrases.append((number, phrase))
    return phrases, problems


def keep_out_problems(text):
    """What is wrong with the lines of a keep-out page's text; [] if nothing."""
    return read_keep_out(text)[1]


def rule(phrase):
    """The pattern for one phrase: in any case, whole words when it is ASCII, its words split by any space, or by
    a hyphen or an underscore, as a file name or a link writes them (`zorblax-corp` for Zorblax Corp)."""
    body = r"(?:\s+|[-_])".join(re.escape(word) for word in phrase.split())
    if phrase.isascii():
        body = rf"(?<!\w){body}(?!\w)"
    return re.compile(body, re.IGNORECASE)


def keep_out_of(root):
    """[(number, pattern)] for the phrases of the brain at `root`; none when it has no keep-out page."""
    path = os.path.join(root, KEEP_OUT_PATH)
    if not os.path.isfile(path):
        return []
    with open(path, encoding="utf-8", errors="replace") as fh:
        return [(number, rule(phrase)) for number, phrase in read_keep_out(fh.read())[0]]


def keep_out_hits(rules, text):
    """[(number, line)] for each phrase found in text, by line, then by number: where, never what."""
    found = set()
    for number, pattern in rules:
        for m in pattern.finditer(text):
            found.add((text.count("\n", 0, m.start()) + 1, number))
    return [(number, line) for line, number in sorted(found)]


def in_keep_out_scope(rel):
    """True for a root-relative path in a folder where a phrase counts."""
    return rel.replace(os.sep, "/").split("/")[0].lower() in KEEP_OUT_SCOPE


def text_of(path):
    """The file's text, or None for one too large, unreadable or binary: what a phrase could not be typed into."""
    try:
        if os.path.getsize(path) > TEXT_LIMIT:
            return None
        with open(path, "rb") as fh:
            data = fh.read()
    except OSError:
        return None
    return None if b"\0" in data else data.decode("utf-8", errors="replace")


def scanned_part(rel, text):
    """(the part of a file a phrase counts in, how many lines come before it), or None where none counts.

    All of a file in KEEP_OUT_SCOPE. Of `hippocampus/index.md`, only `## Gaps`: it is written by hand, names
    pages not written yet, and the MCP `gaps` tool hands it to other programs. The index's listing is written
    from page summaries, which are read where they are; the rest of hippocampus/ is left alone, as above.
    """
    if in_keep_out_scope(rel):
        return text, 0
    if rel.replace(os.sep, "/").lower() == INDEX_PATH:
        m = GAPS.search(text)
        if m:
            return m.group(1), text.count("\n", 0, m.start(1))
    return None


def found_in(rules, rel, text):
    """[(number, line)] for the phrases in the part of the file at `rel` where a phrase counts."""
    part = scanned_part(rel, text)
    if part is None:
        return []
    return [(number, line + part[1]) for number, line in keep_out_hits(rules, part[0])]


def keep_out_file(root, path, rel):
    """[(number, line)] for the phrases of the brain at `root` in the file at `rel`; none for one that is no text."""
    rules = keep_out_of(root)
    text = text_of(path) if rules else None
    return found_in(rules, rel, text) if text is not None else []


def keep_out_tree(root, rules=None):
    """[{path, line, phrase}] for every phrase found in KEEP_OUT_SCOPE; `phrase` is its number on the page."""
    rules = keep_out_of(root) if rules is None else rules
    if not rules:
        return []
    found = []
    for top in KEEP_OUT_SCOPE:
        for dirpath, dirnames, files in os.walk(os.path.join(root, top)):
            dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
            for f in sorted(files):
                text = None if f.startswith(".") else text_of(os.path.join(dirpath, f))
                if text is None:
                    continue
                rel = os.path.relpath(os.path.join(dirpath, f), root).replace(os.sep, "/")
                found += [{"path": rel, "line": line, "phrase": number} for number, line in keep_out_hits(rules, text)]
    index = text_of(os.path.join(root, INDEX_PATH))
    if index is not None:
        found += [{"path": INDEX_PATH, "line": line, "phrase": number} for number, line in found_in(rules, INDEX_PATH, index)]
    return found
