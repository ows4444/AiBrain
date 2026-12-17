"""The owner's keep-out phrases: one line of hippocampus/keep-out.md, added or taken out.

Usage:
    brain keep-out add PHRASE... [--dry-run] [--json]
    brain keep-out remove PHRASE... [--dry-run] [--json]

For the owner to type in the prompt with `!` (`! brain keep-out add "Project
Nightjar"`): the page is theirs alone, and a session that runs this is refused
by the wall (hooks/protect_policy.py). `add` puts `- PHRASE` under `## Phrases`
(at least 3 characters, and none already there in any case); `remove` takes it
out. Nothing it prints or logs repeats the phrase: it is named by its number on
the page, as every finding names it. The phrase stays in the transcript of the
session it was typed in, so session capture keeps no note of that session.
A brain with no keep-out page gets one, from the template.
"""
from log import write as log_write
from owner_page import page_text, with_line, without, write
from refusal import Refused
from vaultlib import KEEP_OUT_MIN, KEEP_OUT_PATH, read_keep_out

HEADING = "Phrases"


def arguments(ap):
    ap.add_argument("verb", choices=("add", "remove"))
    ap.add_argument("phrase", nargs="+")
    ap.add_argument("--dry-run", action="store_true")


def run(root, args):
    phrase = " ".join(" ".join(args.phrase).split())
    text = page_text(root, KEEP_OUT_PATH)
    numbered = read_keep_out(text)[0]
    same = next((n for n, p in numbered if p.casefold() == phrase.casefold()), None)
    if args.verb == "add":
        if len(phrase) < KEEP_OUT_MIN:
            raise Refused(f"brain keep-out: a phrase is at least {KEEP_OUT_MIN} characters, or it is found everywhere")
        if same is not None:
            raise Refused(f"brain keep-out: that phrase is there already, as phrase {same}")
        text = with_line(text, HEADING, f"- {phrase}")
        number = len(read_keep_out(text)[0])
    else:
        if same is None:
            raise Refused("brain keep-out: that phrase is not on the page")
        text = without(text, HEADING, lambda line: " ".join(line.strip()[1:].split()).casefold()
                          == phrase.casefold() and line.strip().startswith("-"))
        number = same
    if not args.dry_run:
        write(root, KEEP_OUT_PATH, text)
    line = log_write(root, "owner", f"keep-out {args.verb} phrase {number}", result=KEEP_OUT_PATH,
                     dry_run=args.dry_run)["line"]
    return {"did": args.verb, "number": number, "page": KEEP_OUT_PATH, "line": line, "written": not args.dry_run}


def render(result, args):
    done = {"add": "added", "remove": "removed"}[result["did"]]
    return (f"keep-out: phrase {result['number']} {done} ({result['page']}; its words are not repeated here)"
            + ("" if result["written"] else ", a dry run: nothing written")
            + f"\n  {'logged' if result['written'] else 'would log'}: {result['line']}")
