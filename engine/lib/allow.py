"""The owner's leave for an action to run with nobody there: one line of hippocampus/policy.md, added or taken out.

Usage:
    brain allow ACTION [--why TEXT] [--dry-run] [--json]
    brain disallow ACTION [--dry-run] [--json]

For the owner to type in the prompt with `!` (`! brain allow session`): the
policy page is theirs alone, and a session that runs this is refused by the
wall (hooks/protect_policy.py), as it is refused any other write of the page.
`allow` adds `- ACTION (WHY; since DATE)` under `## Allowed`; `disallow` takes
that action's line out. Only an action that changes the brain can be allowed
(`brain act` lists them): one that only reads needs no line, and one that
reaches outside the brain or cannot be undone can have none. Each change is
one `owner` line in the log. A brain with no policy page gets one, from the
template.
"""
from log import write as log_write
from owner_page import page_text, with_line, without, write
from refusal import Refused
from vaultlib import ACTIONS, CHANGES, POLICY_PATH, Vault, decide, read_policy
from vault_policy import LINE, closest

HEADING = "Allowed"


def arguments(ap):
    ap.add_argument("action")
    ap.add_argument("--why", default="")
    ap.add_argument("--dry-run", action="store_true")


def named(line, action):
    m = LINE.match(line.strip())
    return bool(m and m.group("name") == action)


def run(root, args):
    verb, action = args.mode, args.action
    if action not in ACTIONS:
        raise Refused(f"brain {verb}: '{action}' is not an action{closest(action, ACTIONS)}; `brain act` lists them")
    if ACTIONS[action].tier != CHANGES:
        raise Refused(f"brain {verb}: the policy does not decide {action}: {decide(action, frozenset())[1]}")
    today = Vault(root).today.isoformat()
    text = page_text(root, POLICY_PATH)
    allowed = read_policy(text)[0]
    if verb == "allow":
        if action in allowed:
            raise Refused(f"brain allow: {action} is allowed already")
        why = " ".join(args.why.split()) or "allowed by the owner"
        text = with_line(text, HEADING, f"- {action} ({why}; since {today})")
    else:
        if action not in allowed:
            raise Refused(f"brain disallow: {action} is not allowed now")
        text = without(text, HEADING, lambda line: named(line, action))
    if not args.dry_run:
        write(root, POLICY_PATH, text)
    line = log_write(root, "owner", f"policy {verb} {action}", result=POLICY_PATH, dry_run=args.dry_run)["line"]
    return {"action": action, "did": verb, "page": POLICY_PATH, "line": line, "written": not args.dry_run}


def render(result, args):
    done = {"allow": "allowed", "disallow": "no longer allowed"}[result["did"]]
    return (f"{result['action']}: {done} ({result['page']})" + ("" if result["written"] else ", a dry run: nothing written")
            + f"\n  {'logged' if result['written'] else 'would log'}: {result['line']}")
