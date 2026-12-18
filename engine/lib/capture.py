"""Keep one line for later: a note in inbox/, where /ingest finds it.

Usage:
    brain capture TEXT ... [--json]

Writes TEXT, as it was given, to inbox/<today>-<slug>.md; the slug is its first
words, and a second note of the same words on the same day gets `-2`. Above it,
a frontmatter `title:`: its first line, cut at a word to 70 characters, which
`brain new episode --from` takes as the episode's title. That is all it does:
no page, no link, no log line; the note is recorded as it arrives
(hippocampus/arrivals.md, arrivals.py), as every inbox note is. /ingest moves inbox notes into
senses/ and encodes them, and logs them then; until then the briefing and the
status line count them. A line that holds what looks like a credential is
refused and nothing is written.
"""
import os

import arrivals
from names import free_name, quoted_line, slug
from refusal import Refused
from secret_scan import scan_text
from vault_model import clock_day

INBOX = "inbox"
SLUG_WORDS, SLUG_CHARS = 6, 48  # of the note's first words, in its file name
TITLE_CHARS = 70  # of its first line, in its title


def title_of(text):
    """The note's first line, cut at a word to TITLE_CHARS, with `…` when it was cut."""
    line = " ".join(text.splitlines()[0].split())
    if len(line) <= TITLE_CHARS:
        return line
    cut = line[:TITLE_CHARS].rsplit(" ", 1)[0] if " " in line[:TITLE_CHARS] else line[:TITLE_CHARS]
    return cut.rstrip(" ,;:.-") + "…"


def capture(root, text, today=None):
    """Write the note; {note, bytes}. Raises Refused for an empty line or one that holds a credential."""
    text = text.strip()
    if not text:
        raise Refused("nothing to capture: give the line to keep")
    found = scan_text(text, personal=False)
    if found:
        raise Refused(f"the line holds a possible credential ({found[0][0]}), which is not repeated here; "
                      "nothing was written")
    day = (today or clock_day()).isoformat()
    folder = os.path.join(root, INBOX)
    os.makedirs(folder, exist_ok=True)
    rel = os.path.join(INBOX, free_name(folder, f"{day}-{slug(text, SLUG_CHARS, SLUG_WORDS) or 'note'}.md"))
    note = f"---\ntitle: {quoted_line(title_of(text))}\n---\n{text}\n"  # the title: none of its own date, so
    with open(os.path.join(root, rel), "w", encoding="utf-8") as fh:  # the same line twice is still a duplicate
        fh.write(note)
    arrivals.record(root, [rel], "capture")
    return {"note": rel, "bytes": len(note.encode("utf-8"))}


def arguments(ap):
    ap.add_argument("text", nargs="+")


def run(root, args):
    try:
        return capture(root, " ".join(args.text))
    except Refused as why:
        raise Refused(f"brain capture: {why}") from None


def render(result, args):
    return f"captured: {result['note']} (/ingest encodes it)"
