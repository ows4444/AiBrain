"""Write one line to the log: the one way a procedure records an operation or a recall.

Usage:
    brain log OP [WHAT ...] [--pages NAME ...] [--result TEXT] [--dry-run] [--json]

    brain log recall "how long should the gap between sessions be" --pages spacing-effect cepeda-2006
    brain log recall "what is the capital of Australia"          no page answered: `-> none`
    brain log recall rehearse fully --pages spacing-effect       the owner recalled it, all of it
    brain log recall rehearse partly --pages testing-effect      recalled, with a gap
    brain log rehearse missed --pages forgetting-curve           the owner did not
    brain log ingest senses/2026-10-09-note.md --result "1 episode, 2 candidates, 4 links"
    brain log decide "weekly review" --pages weekly-review --result "review 2027-01-09"
    brain log rate bad "how far apart should sessions be" --pages spacing-effect   the answer was wrong; this page holds it

Appends `DATE HH:MM <operation> <what> -> <result>` to hippocampus/log.md. The
result is the pages as [[links]], then --result; `none` when there is neither.
WHAT comes before --pages. Nothing is written unless all of this holds:
    the operation is one of CLAUDE.md > Log
    every name under --pages, and every [[link]] typed in WHAT or --result, is
        a page here or in dormant/. An unknown name is refused with the closest
        one: a misspelt page in a recall line strengthens nothing, and no check
        would say so until much later
    a rehearsal line (`recall rehearse fully`, `recall rehearse partly`,
        `rehearse missed`) names a page, and one the owner passed says how
        well: the grade is what the intervals are later fitted to
    a `critic` line names a run as its own log line has it, up to the arrow
        (`2026-12-16 11:22 ingest senses/a.md`), and ends in the verdict:
        `--result "pass"` or `--result "fail: <n> defects"`
    a `rate` line says how the answer was, `bad` (wrong) or `missing` (it left
        out what a page holds), then the question as it was asked, and names
        the pages that hold the right answer. A question no page answers is
        a gap, not a rating
    the line holds no credential
A `rate` line also makes its question one of the owner's own
(motor/eval-questions.json, made when there is none), expecting the pages
named, so `brain eval --root . --questions motor/eval-questions.json` asks it
from then on and an engine change that loses it again is caught (the
pre-commit gate runs that set). A question the set already holds, in the same
words, is not added twice; a set that cannot be read refuses the line.
The date and the time of day are now's, set here: two lines of one day are
then in order whatever order they reach the file in (a log merged from two
copies). WHAT is put on one line; for `recall` it is the
question as it was asked, cut at 120 characters. A page is written by its file
name, whatever name it was given by. Log before a page is removed, renamed or
moved, while its name still resolves. --dry-run prints the line and writes
nothing.
"""
import difflib
import json
import os

from refusal import Refused
from secret_scan import scan_text
from vault_model import clock as vault_clock
from vaultlib import (GRADES, LINK, LOG_LINE, LOG_PATH, OPS, QUESTION_SET, RATINGS, VERDICT, Event, Vault,
                      is_rehearsal_miss, is_rehearsal_pass, run_of)

QUESTION_MAX = 120
HEADER = "---\ntitle: Log\ntype: log\n---\n\n# Log\n\n"
SET_ABOUT = ("The owner's own questions, asked by `brain eval --root . --questions motor/eval-questions.json`. "
             "`expect`: the pages a good answer must use. `covered: false`: no page answers it, and a good answer "
             "says so. A question with `rated` came from an answer the owner judged bad or missing something "
             "(`brain log rate`), on `date`.")


def one_line(text):
    return " ".join(str(text).split())


def page_name(vault, name):
    """How a link to this page is written: its file name, or the name given when the page is in dormant/."""
    link = LINK.fullmatch(name.strip())
    name = (link.group(1) if link else name).strip()
    page = vault.resolve(name)
    if page is not None:
        return page.stem
    if name.lower() in vault.dormant_names:
        return name
    close = difflib.get_close_matches(name.lower(), sorted(vault.names), n=1)
    raise Refused(f"no page named '{name}'" + (f" (closest: {vault.names[close[0]].stem})" if close else ""))


def compose(vault, op, what="", pages=(), result="", clock=""):
    """(the line, the pages it names after the arrow), or Refused: the line breaks a rule of the log.

    `clock` is the time of day the line carries after its date, `HH:MM`; none when empty.
    """
    if op not in OPS:
        raise Refused(f"'{op}' is not an operation of the log; one of: {', '.join(OPS)}")
    # An arrow in the question would be read as the start of the result.
    what = one_line(what).replace("->", "→")
    if op == "recall":
        what = what[:QUESTION_MAX].rstrip()
    if op == "rate":
        rating, _, question = what.partition(" ")
        if rating not in RATINGS or not question:
            raise Refused("a rate line says how the answer was, then the question as it was asked: "
                          + " or ".join(f'`rate {r} "<question>"`' for r in RATINGS))
        if not pages:
            raise Refused("a rate line names the pages that hold the right answer: give --pages; a question no "
                          "page answers is a gap (under Gaps in the index), not a rating")
        what = f"{rating} {question[:QUESTION_MAX].rstrip()}"
    names = []
    for given in pages:
        name = page_name(vault, given)
        if name not in names:
            names.append(name)
    result = one_line(result)
    for typed in LINK.findall(what + " " + result):
        page_name(vault, typed)
    if op == "critic":
        if names or not VERDICT.fullmatch(result):
            raise Refused('a critic line names its run and ends in the verdict, no pages: --result "pass" or '
                          '--result "fail: <n> defects"')
        if not any(run_of(e) == what for e in vault.events if e.op != "critic"):
            raise Refused(f"no line of the log is the run '{what}': give the judged line as the log has it, up to "
                          "its arrow, e.g. `2026-12-16 11:22 ingest senses/a.md`")
    as_read = Event("", None, "", op, "", what, [], True)  # the engine decides what a rehearsal line is
    if (is_rehearsal_pass(as_read) or is_rehearsal_miss(as_read)) and not names:
        raise Refused("a rehearsal line names the pages rehearsed: give --pages")
    if is_rehearsal_pass(as_read) and what.split()[1:] not in ([grade] for grade in GRADES):
        raise Refused("a recall line that starts with `rehearse` is a rehearsal the owner passed, and says how "
                      "well and no more: " + " or ".join(f"`recall rehearse {grade}`" for grade in GRADES))
    after = ", ".join([f"[[{n}]]" for n in names] + ([result] if result else [])) or "none"
    line = " ".join(part for part in (vault.today.isoformat(), clock, op, what, "->", after) if part)
    found = scan_text(line, personal=False)
    if found:
        raise Refused(f"the line holds a possible credential ({found[0][0]}), which is not repeated here")
    return line, names


def lead(existing):
    """What goes before the line: the end of a line left open, and a blank line under prose."""
    out = "" if existing.endswith("\n") else "\n"
    last = existing.rstrip().rsplit("\n", 1)[-1]
    if not LOG_LINE.match(last.strip()) and not existing.endswith("\n\n"):
        out += "\n"  # the first line stands apart from the text above it
    return out


def append(root, line):
    """Add the line to the log: one write, at the end. A log that is missing or empty gets its heading first."""
    path = os.path.join(root, LOG_PATH)
    existing = ""
    if os.path.exists(path):
        with open(path, encoding="utf-8", errors="replace") as fh:
            existing = fh.read()
    blank = not existing.strip()
    with open(path, "w" if blank else "a", encoding="utf-8") as fh:
        fh.write((HEADER if blank else lead(existing)) + line + "\n")


def question_set(root):
    """The owner's question set as it stands, or a new one; Refused when the file is there and is not one."""
    path = os.path.join(root, QUESTION_SET)
    if not os.path.exists(path):
        return {"about": SET_ABOUT, "questions": []}
    try:
        with open(path, encoding="utf-8") as fh:
            spec = json.load(fh)
        if not isinstance(spec["questions"], list):
            raise TypeError("questions")
    except (OSError, ValueError, KeyError, TypeError) as err:
        raise Refused(f"{QUESTION_SET} cannot be read as a question set ({type(err).__name__}), so the rated "
                      "question cannot join it") from None
    return spec


def rated(root, what, names, day):
    """(where the rated question stands in the owner's set: {path, id, added}, the set to write or None).

    The question is the one the line rates, whole and on one line; one the set holds in the same words keeps its
    place and its own pages. A new one takes the next free id `rNN`.
    """
    rating, _, question = one_line(what).partition(" ")
    spec = question_set(root)
    asked = [q for q in spec["questions"] if isinstance(q, dict)]
    same = next((q for q in asked if one_line(q.get("question", "")).lower() == question.lower()), None)
    if same is not None:
        return {"path": QUESTION_SET, "id": same.get("id", ""), "added": False}, None
    ids, number = {q.get("id") for q in asked}, 1
    while f"r{number:02d}" in ids:
        number += 1
    qid = f"r{number:02d}"
    spec["questions"].append({"id": qid, "question": question, "expect": names, "rated": rating,
                              "date": day.isoformat()})
    return {"path": QUESTION_SET, "id": qid, "added": True}, spec


def save_set(root, spec):
    path = os.path.join(root, QUESTION_SET)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(spec, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def write(root, op, what="", pages=(), result="", dry_run=False, today=None, clock=None):
    """Check the line and write it; {line, pages, written} (and `question` for a rate line). Raises Refused, having
    written nothing.

    The line carries the time it is written at. A line dated from outside (`today`) is of
    another day than the clock's, so it carries a time only when `clock` gives one.
    """
    if clock is None:
        clock = "" if today else vault_clock().strftime("%H:%M")
    vault = Vault(root, today=today)
    line, names = compose(vault, op, what, pages, result, clock)
    joined, spec = rated(root, what, names, vault.today) if op == "rate" else (None, None)
    if not dry_run:
        append(root, line)
        if spec is not None:
            save_set(root, spec)
    out = {"line": line, "pages": names, "written": not dry_run}
    if joined:
        out["question"] = joined
    return out


def arguments(ap):
    ap.add_argument("op")
    ap.add_argument("what", nargs="*")
    ap.add_argument("--pages", nargs="*", default=[])
    ap.add_argument("--result", default="")
    ap.add_argument("--dry-run", action="store_true")


def run(root, args):
    try:
        return write(root, args.op, " ".join(args.what), args.pages, args.result, args.dry_run)
    except Refused as why:
        raise Refused(f"brain log: {why}; nothing was written") from None


def render(result, args):
    out = ("logged: " if result["written"] else "would log: ") + result["line"]
    joined = result.get("question")
    if joined:
        where = joined["path"]
        if not joined["added"]:
            out += f"\nthe question is in your question set already, as {joined['id']} ({where})"
        else:
            out += (f"\n{'added' if result['written'] else 'would add'} it to your question set as {joined['id']} "
                    f"({where}): `brain eval --root . --questions {where}` asks it from now on")
    return out
