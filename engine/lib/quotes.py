"""Check every quotation on an episode against its input: word for word, and where it says it is.

Usage:
    brain quotes [PAGE ...] [--show-cuts] [--json]

An episode says what one source said, and a quotation on it is the source's
own words. This reads each episode, or the ones named, and finds every
quotation, counted as `brain ground` counts them (three or more words in
quotation marks), in the episode's `input:` file. A quotation may say where it
is, in brackets right after it:

    "the best gap grows with the delay" (12:30)      a transcript with [mm:ss] marks; (12:30-13:05) a range
    "a review of 254 studies" (page 4)                a document with `Page N` lines or form feeds; (p. 4), (pp. 4-5)

Listed, by line:
    missing    the words are not in the input
    elsewhere  they are, but not within one paragraph of the time it gives, or not on its page
    cut        a cut (`...`) leaves a piece of fewer than two words, which proves nothing, or
               leaves out a negation (not, never, no, ...) that stood between its pieces, so
               the quotation says what the source denied. The negations are English words:
               a cut in another language is checked for its pieces only
    input      the input is not there, or holds no text (a PDF or an image: quote the text
               `brain extract` or the transcription saved beside it)

Compared in any case and any script, punctuation and spacing aside; an
apostrophe is no letter (don't is dont). A position on an input with no marks of
its kind is not checked, and the words are matched anywhere. Not read as
quotations: frontmatter, headings, code. Episodes written by /explore (`origin:
generated`) quote no input and are skipped. A quotation in a script written
without spaces between words (Chinese, Japanese) is checked once it has six
characters, since its words cannot be counted. --show-cuts lists what each cut
leaves out, to read for a cut that changes the meaning another way.

It reads words, not meaning: a cut that drops no negation and still turns the
source around passes. Exits 1 when it lists anything. Reads only.
From quotes.py (MIT): the same checks, over any script.
"""
import bisect
import os
import re
import unicodedata

from ground import INLINE_CODE, QUOTE, QUOTE_WORDS, blank, blocks
from refusal import Refused
from vaultlib import GENERATED, Vault

TIME = r"\d{1,2}(?::\d{2}){1,2}"
# A position, in brackets right after the closing quotation mark.
POSITION = re.compile(rf"\s*\(\s*(?:(?P<t1>{TIME})(?:\s*[-–]\s*(?P<t2>{TIME}))?"
                      r"|(?:pp?\.?|pages?)\s*(?P<p1>\d+)(?:\s*[-–]\s*(?P<p2>\d+))?)\s*\)", re.I)
TIME_MARK = re.compile(rf"^\s*(?:\*\*)?\[({TIME})\](?:\*\*)?\s*(.*)$")  # a transcript paragraph opens with [mm:ss]
PAGE_LINE = re.compile(r"^\s*\[?page\s+(\d+)\]?\s*$", re.I)
CUT = re.compile(r"\.\.\.|…")
NEGATION = re.compile(r"\b(never|not|no|none|nothing|nobody|without|cannot|neither|nor|hardly|cant|dont|doesnt|"
                      r"didnt|isnt|arent|wasnt|werent|wont|wouldnt|shouldnt|couldnt)\b")
UNSPACED = 2 * QUOTE_WORDS  # characters, for a script that puts no space between words
TEXT_LIMIT = 8 * 1024 * 1024
SHOWN = 80  # characters of a quotation in a listed line


ASCII_GAP = re.compile(r"[^0-9a-z\u0080-\U0010ffff]+")  # ASCII that is no letter or digit
NOT_ASCII = re.compile(r"[\u0080-\U0010ffff]")


def kept(m):
    """A character outside ASCII as it is compared: a letter, digit or mark stays, anything else is a space."""
    return m.group(0) if unicodedata.category(m.group(0))[0] in "LNM" else " "


def words(text):
    """The text as it is compared: one space between words, any case, no punctuation, no apostrophes.

    Letters, digits and marks are kept in any script; a mark belongs to its letter, as vault_model.tokens has it.
    ASCII is sorted by a pattern and only the rest a character at a time, so a long English input stays quick.
    """
    if not text.isascii():
        text = unicodedata.normalize("NFKC", text)
    text = ASCII_GAP.sub(" ", text.casefold().replace("’", "").replace("'", ""))
    if not text.isascii():
        text = NOT_ASCII.sub(kept, text)
    return " ".join(text.split())


def seconds(time):
    n = 0
    for part in time.split(":"):
        n = n * 60 + int(part)
    return n


class Source:
    """An input's text, in the parts its marks make, each part compared only once asked for.

    `kind` is timed (paragraphs opened by [mm:ss]), paged (`Page N` lines or form feeds) or plain. A quotation
    with a position is looked for in the parts it points at first, so a long input is read whole only for a
    quotation that has no position or is not where it says.
    """

    def __init__(self, kind, parts):
        self.kind, self.parts = kind, parts  # timed: [(seconds, text)]; paged: {page: text}; plain: text
        self.compared, self.all = {}, None

    def part(self, key):
        if key not in self.compared:
            raw = self.parts[key][1] if self.kind == "timed" else self.parts.get(key, "")
            self.compared[key] = words(raw)
        return self.compared[key]

    def whole(self):
        if self.all is None:
            if self.kind == "plain":
                self.all = words(self.parts)
            else:
                keys = range(len(self.parts)) if self.kind == "timed" else sorted(self.parts)
                self.all = " ".join(self.part(k) for k in keys)
        return self.all

    def near(self, position):
        """The text the position points at, or None when the input has no marks of its kind (it is not checked)."""
        if self.kind == "timed" and position.get("t1"):
            times = [t for t, _ in self.parts]
            start, end = seconds(position["t1"]), seconds(position.get("t2") or position["t1"])
            lo, hi = bisect.bisect_right(times, start) - 1, bisect.bisect_right(times, end) - 1
            # A line can straddle two paragraphs: one either side counts as the place.
            return " ".join(self.part(k) for k in range(max(0, lo - 1), min(len(self.parts), hi + 2)))
        if self.kind == "paged" and position.get("p1"):
            first, last = int(position["p1"]), int(position.get("p2") or position["p1"])
            return " ".join(self.part(n) for n in range(first, last + 1))
        return None


def read_source(path):
    """The input as a Source; None when it holds no text (too large, unreadable, binary)."""
    try:
        if os.path.getsize(path) > TEXT_LIMIT:
            return None
        with open(path, "rb") as fh:
            data = fh.read()
    except OSError:
        return None
    if b"\0" in data:
        return None
    text = data.decode("utf-8", errors="replace")
    paragraphs, current = [], None
    for line in text.splitlines():
        m = TIME_MARK.match(line)
        if m:
            current = [seconds(m.group(1)), [m.group(2)]]
            paragraphs.append(current)
        elif current is not None:
            current[1].append(line)  # a paragraph goes on until the next mark
    if paragraphs:
        return Source("timed", [(t, "\n".join(lines)) for t, lines in paragraphs])
    if "\f" in text:
        return Source("paged", dict(enumerate(text.split("\f"), 1)))
    pages, current = {}, None
    for line in text.splitlines():
        m = PAGE_LINE.match(line)
        if m:
            current = pages.setdefault(int(m.group(1)), [])
        elif current is not None:
            current.append(line)
    if pages:
        return Source("paged", {n: "\n".join(lines) for n, lines in pages.items()})
    return Source("plain", text)


def find(piece, hay, at):
    """(start, end) of the piece in hay from `at`, or None: as whole words where its script spaces them.

    Both are compared text, one space between words, so a word's edge is a space or an end.
    """
    i = hay.find(piece, at)
    if piece.isascii():
        while i >= 0 and not ((i == 0 or hay[i - 1] == " ") and (i + len(piece) == len(hay) or hay[i + len(piece)] == " ")):
            i = hay.find(piece, i + 1)
    return None if i < 0 else (i, i + len(piece))


def in_order(pieces, hay):
    """(the first piece not found in order or None, the text between the pieces found)."""
    at, gaps = 0, []
    for k, piece in enumerate(pieces):
        found = find(piece, hay, at)
        if not found:
            return piece, gaps
        if k:
            gaps.append(hay[at:found[0]].strip())
        at = found[1]
    return None, gaps


def where(position):
    if position.get("t1"):
        return position["t1"] + (f"-{position['t2']}" if position.get("t2") else "")
    return "page " + position["p1"] + (f"-{position['p2']}" if position.get("p2") else "")


def judge(said, position, source, name):
    """(kind, why) for what is wrong with one quotation, or None; and what its cuts leave out."""
    pieces = [w for w in (words(p) for p in CUT.split(said)) if w]
    if len(pieces) > 1 and any(len(p.split()) < 2 and p.isascii() for p in pieces):
        return ("cut", "a piece of the cut is under two words, which proves nothing"), []
    pointed = source.near(position) if position else None
    missing, gaps = in_order(pieces, pointed) if pointed is not None else (True, [])
    if missing:  # not where it says, or it says nowhere: is it in the input at all?
        missing, gaps = in_order(pieces, source.whole())
        if missing:
            return ("missing", f"not in {name}"), []
        if pointed is not None:
            return ("elsewhere", f"in {name}, but not at {where(position)}"), []
    for gap in gaps:
        m = NEGATION.search(gap)
        if m:
            return ("cut", f"the cut leaves out '{m.group(1)}', which stood between its pieces"), gaps
    return None, gaps


def checked_length(said):
    """True for a quotation long enough to be one: QUOTE_WORDS words, or UNSPACED characters in an unspaced script."""
    w = words(CUT.sub(" ", said))
    return len(w.split()) >= QUOTE_WORDS or (not w.isascii() and len(w.replace(" ", "")) >= UNSPACED)


def quotations(page):
    """[(line, the words quoted, the position or {})] for each quotation in the page's prose."""
    out = []
    for first, lines in blocks(page.text):
        block = INLINE_CODE.sub(blank, "\n".join(lines))
        for m in QUOTE.finditer(block):
            said = " ".join((m.group(1) or m.group(2)).split())
            if not checked_length(said):
                continue
            pm = POSITION.match(block, m.end())
            position = {k: v for k, v in pm.groupdict().items() if v} if pm else {}
            out.append((first + block.count("\n", 0, m.start()), said, position))
    return out


def check(root, pages, show_cuts=False):
    """{checked, problems, skipped, cuts} for the episodes `pages` of the brain at `root`; inputs are read from there."""
    sources, problems, skipped, cuts = {}, [], [], []
    counted = {"episodes": 0, "quotes": 0, "positions": 0}
    for page in pages:
        if page.fields.get("origin") == GENERATED:
            continue
        found = quotations(page)
        name = str(page.fields.get("input") or "").strip()
        if not found:
            continue
        if not name:
            skipped.append({"page": page.rel, "why": "no input: an episode of the owner's or one from before inputs"})
            continue
        path = os.path.join(root, *name.split("/"))
        if name not in sources:
            sources[name] = read_source(path) if os.path.isfile(path) else "absent"
        source = sources[name]
        if source == "absent" or source is None:
            why = f"its input {name} is not there" if source == "absent" else f"its input {name} holds no text"
            problems.append({"page": page.rel, "line": 1, "kind": "input", "quote": "", "why": why})
            continue
        counted["episodes"] += 1
        for line, said, position in found:
            counted["quotes"] += 1
            if position and source.near(position) is not None:
                counted["positions"] += 1
            wrong, gaps = judge(said, position, source, name)
            shown = said if len(said) <= SHOWN else said[:SHOWN - 3] + "..."
            if wrong:
                problems.append({"page": page.rel, "line": line, "kind": wrong[0], "quote": shown, "why": wrong[1]})
            if show_cuts and gaps:
                cuts.append({"page": page.rel, "line": line, "quote": shown, "left_out": gaps})
    return {"checked": counted, "problems": problems, "skipped": skipped, "cuts": cuts}


def arguments(ap):
    ap.add_argument("pages", nargs="*", help="episodes by file name, title or alias; none: every episode")
    ap.add_argument("--show-cuts", action="store_true")


def run(root, args):
    vault = Vault(root)
    if not args.pages:
        return check(vault.root, vault.of_type("episode"), args.show_cuts)
    chosen = []
    for name in args.pages:
        page = vault.resolve(name)
        if page is None:
            raise Refused(f"brain quotes: no page named {name}")
        if page.type != "episode":
            raise Refused(f"brain quotes: {page.rel} is a {page.type or 'page'}; quotations are checked on episodes, "
                          "against their input")
        chosen.append(page)
    return check(vault.root, chosen, args.show_cuts)


def render(result, args):
    c, problems = result["checked"], result["problems"]
    what = (f"{c['quotes']} quotation{'' if c['quotes'] == 1 else 's'} on {c['episodes']} "
            f"episode{'' if c['episodes'] == 1 else 's'}")
    if c["quotes"] and c["positions"] < c["quotes"]:
        what += f" ({c['positions']} at a position checked)"
    out = [f"quotes: {what}" + (f"; {len(problems)} listed" if problems else ", each in its input word for word")]
    for p in problems:
        quoted = f' "{p["quote"]}"' if p["quote"] else ""
        out.append(f"  {p['page']}:{p['line']}: {p['kind']}{quoted}: {p['why']}")
    for s in result["skipped"]:
        out.append(f"  not checked: {s['page']}: {s['why']}")
    for c in result["cuts"]:
        out.append(f"  cut {c['page']}:{c['line']} \"{c['quote']}\" leaves out: " + " | ".join(c["left_out"]))
    if problems:
        out.append("  for each: copy the words from the input as they stand (cut with ...), give the position they "
                   "are at, or take off the quotation marks and say it as the source's claim")
    return "\n".join(out)


def exit_code(result):
    return 1 if result["problems"] else 0
