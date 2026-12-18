#!/usr/bin/env python3
"""PreToolUse: the owner's pages, policy, keep-out and approvals, are written by the owner alone.

hippocampus/policy.md says what the brain may do with nobody there; `brain act`
reads it each time an action is asked for (lib/vault_policy.py). A run that
could write the page could allow itself anything.

hippocampus/keep-out.md lists the words no page of the brain may hold
(lib/vault_keep_out.py). A run that could write it could take a phrase off the
list to silence a finding instead of rewriting the page.

hippocampus/approvals.md holds the owner's approvals of specs, plan steps and
decisions (lib/approve.py). A run that could write it could approve its own work.

So each is the owner's to change, by hand in their own editor, or with the
commands made for it (`brain allow`, `brain disallow`, `brain keep-out`,
`brain approve`; the approvals only by the command). `brain approve`, `brain
link` and `brain step run` a session may run on the owner's yes in a question
box that names the command word for word, once (owner_said_yes); the rest
they type with `!` in the prompt: a command typed so runs in the prompt's own
shell, and no tool hook sees it. This hook refuses a Write, Edit, MultiEdit or
NotebookEdit of any of these pages, a shell command that would change, replace or
remove one, and any of those commands run by a session, and says what to do
instead: show the owner the line, or the command to type.

The shell check is best-effort, as protect_senses' is: it catches the common
ways a shell changes a file (rm, mv, sed -i, >, tee, cp onto it). A command
that hides the name is not seen here. `git diff` shows any change to the pages
before it is committed, and a run nobody watches is given no shell to begin with.

Needs nothing but the standard library and shared.py beside it, like the other
walls over what must not be undone or given away. Runs on its own, or as one
of gate.py's walls.
"""
import json
import os
import re

import shared

POLICY = os.path.join("hippocampus", "policy.md")
KEEP_OUT = os.path.join("hippocampus", "keep-out.md")
APPROVALS = os.path.join("hippocampus", "approvals.md")
MESSAGE = ("Blocked: hippocampus/policy.md says what this brain may do with nobody there, and only the owner writes "
           "it, by hand. Show them the line to add under `## Allowed` (`- <action> (why)`; `brain act` lists the "
           "actions) and why; `brain check` will read what they wrote.")
KEEP_OUT_MESSAGE = ("Blocked: hippocampus/keep-out.md lists the words no page may hold, and only the owner writes it, "
                    "by hand. To keep a word out, show them the line to add under `## Phrases` (`- <phrase>`); a "
                    "finding is fixed in the page, by role or by taking the words out, never by changing the list.")


def changes(page):
    """The shell patterns that change, replace or remove the page whose file name `page` is (a pattern)."""
    path = shared.path_to(page)
    # Each pattern stays on one line so prose in a heredoc does not trip it.
    return [re.compile(p, re.I | re.M) for p in shared.shell_changes(path) + [
        rf"(?:^|[\s;&|(])(?:cp|mv|rsync|install|ditto|ln)\s[^|;&\n]*{path}",  # a copy or a move onto it replaces it
    ]]


# The owner's own commands for the two pages: run by a session, they are refused like any other write of them.
# Only where `brain` is what runs: at the start of a command, or after `;`, `&&`, `||`, `|`, `(` or `$(`, maybe
# behind `VAR=value`, `env`, or an interpreter and a path (`python3 engine/bin/brain`). Quoted text and the body
# of a heredoc are what a command says, not what it runs (a commit message, an echo, a file being written), so
# they are taken out first; what `bash -c "..."` or `eval "..."` hands a shell to run is read as a command.
OWNER_COMMANDS = re.compile(r"(?:^|[;&|(\n]|\$\()\s*(?:\w+=\S*\s+)*(?:env\s+)?(?:\S*python[\d.]*\s+)?(?:\S*/)?"
                            r"brain\s+(?:allow|disallow|keep-out|link|step\s+run|approve(?!\s+waiting\b))\b")
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?^\s*\2\s*$", re.S | re.M)
QUOTED = re.compile(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"")
HANDED = re.compile(r"(?:\b(?:ba|z|da)?sh\s+-c|\beval)\s+('[^']*'|\"(?:[^\"\\]|\\.)*\")")


def runs_owner_command(command):
    """Whether the shell would run `brain allow`, `disallow` or `keep-out` (OWNER_COMMANDS), not only say it."""
    if any(runs_owner_command(m.group(1)[1:-1]) for m in HANDED.finditer(command)):
        return True
    bare = QUOTED.sub("''", HEREDOC.sub("", command))
    return bool(OWNER_COMMANDS.search(bare))
OWNER_COMMAND_MESSAGE = ("Blocked: `brain allow`, `brain disallow`, `brain keep-out` and any `--force` change what only "
                         "the owner decides, and a yes in a question box is not enough for them. Show the owner the "
                         "command, and let them type it themselves with `!` in the prompt (for example `! brain allow "
                         "session`); never run it for them.")
ASK_MESSAGE = ("Blocked: `brain approve`, `brain link` and `brain step run` change what only the owner decides. Ask them "
               "in a question box (AskUserQuestion) whose question names this exact command in backticks, with an "
               "option whose label starts with Yes; on that yes, run the command as written, once.")
TYPED_ONLY = re.compile(r"brain\s+(?:allow|disallow|keep-out)\b|--force\b")


def fold(text):
    return " ".join(str(text).split())


def owner_said_yes(data, command):
    """Whether the owner's latest answer in a question box said yes to this command, and it has not run since.

    The answer is read from the session's transcript (Claude Code writes it, as the owner's choice): its
    question names the command in backticks, word for word, and the option chosen is one offered whose label
    starts with Yes. One yes runs the command once: a run of the same command after the answer that came back
    without an error uses it up.
    Best-effort, as every wall here: a transcript written by another hand is not seen as such.
    """
    path = str(data.get("transcript_path") or "")
    if not path or not os.path.isfile(path):
        return False
    want, entries = f"`{fold(command)}`", []
    for line in shared.transcript_tail(path)[0]:
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict) and not entry.get("isSidechain"):
            entries.append(entry)
    answered = None
    for i, entry in enumerate(entries):
        result = entry.get("toolUseResult") if entry.get("type") == "user" else None
        if isinstance(result, dict) and isinstance(result.get("answers"), dict):
            answered = (i, result)
    if answered is None:
        return False
    at, result = answered
    yes = False
    for q in result.get("questions") or []:
        if not isinstance(q, dict) or want not in fold(q.get("question", "")):
            continue
        offered = {str(o.get("label", "")).strip() for o in q.get("options") or [] if isinstance(o, dict)}
        chosen = str(result["answers"].get(q.get("question"), "")).strip()
        yes = yes or (chosen in offered and chosen.lower().startswith("yes"))
    if not yes:
        return False
    # A run of it since uses the yes up: a call of this command that came back without an error. A call still
    # waiting for its result is this one, or one beside it in the same turn; a refused one ran nothing.
    calls, done = set(), set()
    for entry in entries[at + 1:]:
        content = (entry.get("message") or {}).get("content")
        for item in content if isinstance(content, list) else []:
            if not isinstance(item, dict):
                continue
            if item.get("type") == "tool_use" and item.get("name") == "Bash" \
                    and fold((item.get("input") or {}).get("command", "")) == fold(command):
                calls.add(item.get("id"))
            elif item.get("type") == "tool_result" and not item.get("is_error"):
                done.add(item.get("tool_use_id"))
    return not (calls & done)

# Each owner page: its path, what the error log calls it, the message, the shell patterns.
APPROVALS_MESSAGE = ("Blocked: hippocampus/approvals.md holds the owner's approvals, and only `brain approve`, on the "
                     "owner's yes, writes it. Ask them in a question box naming the command (`brain approve waiting` "
                     "lists what waits); never write an approval for them.")
PAGES = ((POLICY, "policy", MESSAGE, changes(r"policy\.md")),
         (KEEP_OUT, "keep-out", KEEP_OUT_MESSAGE, changes(r"keep-out\.md")),
         (APPROVALS, "approvals", APPROVALS_MESSAGE, changes(r"approvals\.md")))


def check(data):
    """The wall: a Verdict when the call would write an owner page, or a shell command would change one."""
    tool, args = data.get("tool_name", ""), data.get("tool_input", {}) or {}
    if tool == "Bash":
        command = str(args.get("command", ""))
        if runs_owner_command(command):
            if TYPED_ONLY.search(command):
                return shared.block("protect_policy", "owner-command", OWNER_COMMAND_MESSAGE)
            if owner_said_yes(data, command):
                return None  # the owner chose yes to this command, word for word, in a question box
            return shared.block("protect_policy", "owner-command", ASK_MESSAGE)
        for _, kind, message, patterns in PAGES:
            if any(p.search(command) for p in patterns):
                return shared.block("protect_policy", kind, message)
        return None
    path = args.get("file_path") or args.get("notebook_path") or ""
    if not path:
        return None
    # macOS and Windows file systems are case-insensitive: Hippocampus/Policy.md is hippocampus/policy.md.
    rel = shared.fold(shared.from_root(path))
    for page, kind, message, _ in PAGES:
        if rel == page:
            return shared.block("protect_policy", kind, message)
    return None


if __name__ == "__main__":
    shared.main(("protect_policy", check))
