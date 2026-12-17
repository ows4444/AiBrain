#!/usr/bin/env python3
"""PreToolUse: the owner's pages, policy and keep-out, are written by the owner alone.

hippocampus/policy.md says what the brain may do with nobody there; `brain act`
reads it each time an action is asked for (lib/vault_policy.py). A run that
could write the page could allow itself anything.

hippocampus/keep-out.md lists the words no page of the brain may hold
(lib/vault_keep_out.py). A run that could write it could take a phrase off the
list to silence a finding instead of rewriting the page.

So each is the owner's to change, by hand in their own editor, or with the
commands made for it (`brain allow`, `brain disallow`, `brain keep-out`), which
they type with `!` in the prompt: a command typed so runs in the prompt's own
shell, and no tool hook sees it. This hook refuses a Write, Edit, MultiEdit or
NotebookEdit of either page, a shell command that would change, replace or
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
import os
import re

import shared

POLICY = os.path.join("hippocampus", "policy.md")
KEEP_OUT = os.path.join("hippocampus", "keep-out.md")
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
                            r"brain\s+(?:allow|disallow|keep-out)\b")
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?^\s*\2\s*$", re.S | re.M)
QUOTED = re.compile(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"")
HANDED = re.compile(r"(?:\b(?:ba|z|da)?sh\s+-c|\beval)\s+('[^']*'|\"(?:[^\"\\]|\\.)*\")")


def runs_owner_command(command):
    """Whether the shell would run `brain allow`, `disallow` or `keep-out` (OWNER_COMMANDS), not only say it."""
    if any(runs_owner_command(m.group(1)[1:-1]) for m in HANDED.finditer(command)):
        return True
    bare = QUOTED.sub("''", HEREDOC.sub("", command))
    return bool(OWNER_COMMANDS.search(bare))
OWNER_COMMAND_MESSAGE = ("Blocked: `brain allow`, `brain disallow` and `brain keep-out` change pages only the owner "
                         "writes. Show the owner the command, and let them type it themselves with `!` in the prompt "
                         "(for example `! brain allow session`); never run it for them.")

# Each owner page: its path, what the error log calls it, the message, the shell patterns.
PAGES = ((POLICY, "policy", MESSAGE, changes(r"policy\.md")),
         (KEEP_OUT, "keep-out", KEEP_OUT_MESSAGE, changes(r"keep-out\.md")))


def check(data):
    """The wall: a Verdict when the call would write an owner page, or a shell command would change one."""
    tool, args = data.get("tool_name", ""), data.get("tool_input", {}) or {}
    if tool == "Bash":
        command = str(args.get("command", ""))
        if runs_owner_command(command):
            return shared.block("protect_policy", "owner-command", OWNER_COMMAND_MESSAGE)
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
