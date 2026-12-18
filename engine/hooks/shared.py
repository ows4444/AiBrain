"""What the hooks share: where the brain is, what a tool call would write, and how a wall answers.

A wall is a function of one tool call (the JSON Claude Code hands a hook) that
returns nothing, or a Verdict: `block` (the call is refused, with a message for
the model) or `ask` (the owner is asked first). Each wall lives in its own file,
which still runs on its own (`python3 protect_log.py < call.json`); gate.py runs
every wall of an event in one process. Both go through `main` here, so a wall
answers the same either way:

    not a brain, or a call that cannot be read    nothing: exit 0
    a block                                       its message on stderr, one line in
                                                  the error log, exit 2
    an ask                                        the decision as JSON on stdout, exit 0
    a wall that raises                            one line in the error log; then the
                                                  call is blocked when it writes into
                                                  senses/ or cortex/decisions/, where
                                                  nothing can be undone, or the policy
                                                  page, or is a shell command run from
                                                  inside senses/, and let through
                                                  anywhere else

Standard library only, and nothing from engine/lib: a wall must not fail open
because an import broke. The error log is the one thing borrowed from there,
inside a guard, since a log that cannot be written is no reason to fail.

lib/ keeps its own copies of what is here, for the commands: vault_model's
find_brain, session_brain, is_brain, MEMORY_DIRS, PROJECTS_DIR and clock_day, errlog's
brain_of, link_check's expected_of and status_of. A wall must not need the
library and the library must not need the hooks, so the copies stay; a test
holds them to the same answers (tests/test_walls.py).
"""
import collections
import contextlib
import datetime
import json
import os
import re
import sys

HOOKS = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HOOKS, "..", "lib")
MEMORY_DIRS = ("cortex", "hippocampus")  # a folder holding both is a brain
PROJECTS_DIR = "prefrontal"
CHARACTER_FILE = "CHARACTER.md"  # at the brain's root; its `## Traits` are checked, its prose is the owner's
WRITES = ("Write", "Edit", "MultiEdit")
CLOCK_ENV = "BRAIN_TODAY"  # the day taken as today, for tests (vault_model.clock is the library's copy)
FRONTMATTER = re.compile(r"\A---\r?\n(.*?)\r?\n---", re.S)
# Quotes are legal YAML and the schema check strips them, so a wall must too.
STATUS = re.compile(r"^status:\s*[\"']?(\w+)", re.M)
EXPECTED = re.compile(r"^## Expected\s*\n(.*?)(?=^## |\Z)", re.S | re.M)


def word(name):
    """A pattern for the folder or the file itself, not a name that only contains it (`senses-old`, `senses.md`)."""
    return rf"(?<![\w.-]){name}(?![\w.-])"


def path_to(name):
    """The same with whatever path leads to it: `senses`, `./senses`, `brain/senses`."""
    return r"(?:\./|[\w./-]*/)?" + word(name)


def shell_changes(path):
    """Patterns for the common ways a shell changes or removes what `path` (a pattern, from path_to) names.

    rm and its kin, an edit in place (sed -i), a redirect onto it, and tee. Each stays on one line, so
    prose in a heredoc does not trip it. Best-effort: a command that hides the name is not seen. A wall
    adds what is its own: stepping into senses/ first, a copy onto the policy page.

    An edit in place is `-i` alone, `-i` at the end of a cluster of switches (`perl -pi`, `sed -Ei`), or
    `--in-place`. A cluster is of the switches that take no value, so `perl -MList::Util` (a module,
    whose name holds an i) is no edit.
    """
    return [rf"(?:^|[\s;&|(])(?:rm|unlink|truncate|shred)\s[^|;&\n]*{path}",
            rf"(?:^|[\s;&|(])(?:sed|perl|ruby)\s+(?:-\S*\s+)*-(?:-in-place\b|[alnpswer]*i)\S*[^|;&\n]*{path}",
            rf"(?:^|[\s\d&])>>?\s*{path}",
            rf"(?:^|[\s;&|(])tee\b(?:\s+-\S+)*\s+{path}"]


SENSES_WORD = re.compile(word("senses"), re.I)
# What is written there is never undone, or (the policy page) decides what may run with nobody there.
IRREVERSIBLE = ("senses" + os.sep, os.path.join("cortex", "decisions", ""), os.path.join("hippocampus", "policy.md", ""),
                os.path.join("hippocampus", "runs.md", ""), os.path.join("hippocampus", "approvals.md", ""))
POLICY_WORD = re.compile(word(r"policy\.md"), re.I)
RUNS_WORD = re.compile(word(r"(?:runs|approvals)\.md"), re.I)
# A project page: what proves its steps and how far they are trusted are the owner's (protect_steps).
PROJECT_PAGE = re.compile(r"^prefrontal[/\\][^/\\]+[/\\]claude\.md$", re.I)

# Of a transcript, what is read from its end: a long session's is many megabytes, and a hook runs at every stop.
TAIL_BYTES = 4_000_000

# block: the call is refused. ask: the owner is asked. `kind` is the rule that refused, for
# the error log (None: nothing more to log); `detail` is what the log keeps, when it is not the message.
Verdict = collections.namedtuple("Verdict", "decision source kind message detail")


def clock_day():
    """Today's date: the machine's, or the day BRAIN_TODAY names (YYYY-MM-DD); refused if it is no such day."""
    day = os.environ.get(CLOCK_ENV, "").strip()
    if not day:
        return datetime.date.today()
    try:
        return datetime.date.fromisoformat(day)
    except ValueError:
        raise ValueError(f"{CLOCK_ENV}={day!r} is not a day written YYYY-MM-DD") from None


def is_brain(root):
    """A brain is a folder holding both cortex/ and hippocampus/; the hooks stay silent anywhere else."""
    return all(os.path.isdir(os.path.join(root, d)) for d in MEMORY_DIRS)


def find_brain(start):
    """The nearest folder at or above `start` that is a brain, else None.

    A session opened in prefrontal/<name>/ is still inside its brain.
    """
    here = os.path.realpath(start)
    while True:
        if is_brain(here):
            return here
        parent = os.path.dirname(here)
        if parent == here:
            return None
        here = parent


ROOT_ENV = "BRAIN_ROOT"  # the brain of a session opened in no brain (vault_model.session_brain is the library's copy)


def session_brain(start):
    """The brain a session started at `start` works on: the nearest at or above it, else the one $BRAIN_ROOT
    names when that is a brain, else None. So with BRAIN_ROOT set for every session, one opened in another
    project still has its briefing, prompt recall and recall check, and its walls guard the brain."""
    found = find_brain(start)
    if found:
        return found
    named = os.environ.get(ROOT_ENV, "").strip()
    return os.path.realpath(named) if named and is_brain(named) else None


# Where the session started, and its brain: that folder itself when it is in none, which
# is_brain then says, so the plugin can be enabled in projects that are not brains.
START = os.path.realpath(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
ROOT = session_brain(START) or START
# A session opened in another project, with its brain found through BRAIN_ROOT: its walls judge only
# the calls that reach into the brain (reaches_brain), and leave the project's own files alone.
AWAY = find_brain(START) is None and is_brain(ROOT)


def fold(path):
    """A path as the file system compares it: macOS and Windows take Cortex/ for cortex/."""
    return path.lower() if sys.platform == "darwin" else os.path.normcase(path)


def full_path(path, start=None):
    """The file a tool call names; a relative path is taken from `start`, or from where the session started."""
    return os.path.realpath(path if os.path.isabs(path) else os.path.join(start or START, path))


def within(path, folder):
    """True when `path` is `folder` or below it, as the file system compares them. Both are full paths."""
    a, b = fold(path), fold(folder)
    return a == b or a.startswith(b + os.sep)


def shell_folder(data):
    """The folder the shell of a Bash call stands in: the `cwd` Claude Code hands every hook.

    A shell keeps its folder between calls, so it is not always where the session started;
    that is the answer only when the call does not say.
    """
    cwd = data.get("cwd")
    return os.path.realpath(cwd) if cwd and isinstance(cwd, str) else START


def from_root(path):
    """The file a tool call names, as a path from the brain's root."""
    return os.path.relpath(full_path(path), ROOT)


def text_after(tool, args, before):
    """The text a Write, Edit or MultiEdit would leave in a file that holds `before`."""
    if tool == "Write":
        return args.get("content", "")
    edits = args.get("edits") if tool == "MultiEdit" else [args]
    text = before
    for e in edits or []:
        old, new = e.get("old_string", ""), e.get("new_string", "")
        text = text.replace(old, new) if e.get("replace_all") else text.replace(old, new, 1)
    return text


def expected_of(text):
    """A decision's `## Expected` section, with its white space folded: what is frozen once it is decided."""
    m = EXPECTED.search(text)
    return " ".join(m.group(1).split()) if m else ""


def status_of(text):
    """The status in the frontmatter only: a `status:` line in the body is prose."""
    front = FRONTMATTER.match(text)
    m = STATUS.search(front.group(1)) if front else None
    return m.group(1) if m else None


def transcript_tail(path):
    """(the lines of the end of a session's transcript, whether its beginning was left out).

    When it was, the first line is cut short and is no entry: the caller drops it, or passes over it.
    """
    size = os.path.getsize(path)
    with open(path, "rb") as fh:
        fh.seek(max(0, size - TAIL_BYTES))
        return fh.read().decode("utf-8", "replace").splitlines(), size > TAIL_BYTES


def note(source, kind, detail=None):
    """One line in the error log (lib/errlog.py); with no detail, the exception being handled. Never raises."""
    with contextlib.suppress(Exception):  # the log must not add a way to fail
        sys.path.insert(0, LIB)
        from errlog import note as write
        write(source, kind, detail)


def block(source, kind, message, detail=None):
    return Verdict("block", source, kind, message, detail)


def ask(source, reason):
    return Verdict("ask", source, None, reason, None)


def irreversible(data):
    """True when the call writes where nothing can be undone, senses/ or cortex/decisions/, or decides what may
    run: the policy page, the record of what was run (hippocampus/runs.md), a project page.

    A shell command counts when it names senses, the policy page or the runs record, which are what a wall reads
    commands for, or when its shell stands in senses/, where a name with no folder before it is an input.
    """
    args = data.get("tool_input")
    args = args if isinstance(args, dict) else {}
    if data.get("tool_name") == "Bash":
        command = str(args.get("command", ""))
        return bool(SENSES_WORD.search(command) or POLICY_WORD.search(command) or RUNS_WORD.search(command)
                    or within(shell_folder(data), os.path.join(ROOT, "senses")))
    path = str(args.get("file_path") or args.get("notebook_path") or "")
    return bool(path) and (fold(from_root(path) + os.sep).startswith(IRREVERSIBLE)
                           or bool(PROJECT_PAGE.match(from_root(path))))


def judge(walls, data):
    """The verdicts of these walls on one call, in their order; `walls` is (name, function of the call) pairs.

    A wall that raises is logged and then counted as a block or as nothing, by where the call writes.
    """
    verdicts = []
    for source, wall in walls:
        try:
            verdict = wall(data)
        except Exception:  # noqa: BLE001  whatever broke, the answer must still be one of the two
            note(source, "error")
            verdict = None
            if irreversible(data):
                verdict = block(source, None, f"Blocked: {source} failed before it could check this call, and nothing "
                                              "goes into senses/ or cortex/decisions/ unchecked, nor into the "
                                              "policy page, and no shell command runs from inside senses/: none of "
                                              "it can be taken back by the run that wrote it. `brain errors` shows "
                                              "what failed.")
        if verdict is not None:
            verdicts.append(verdict)
    return verdicts


def settle(verdicts):
    """Say what the verdicts come to, as Claude Code reads a hook; the exit code."""
    blocks = [v for v in verdicts if v.decision == "block"]
    for v in blocks:
        print(v.message, file=sys.stderr)
        if v.kind:
            note(v.source, v.kind, v.detail or v.message)
    if blocks:
        return 2
    if verdicts:  # what is left asks the owner
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                                 "permissionDecisionReason": verdicts[0].message}}))
    return 0


# A shell command that runs the brain's own command, which works on $BRAIN_ROOT from any folder.
BRAIN_COMMAND = re.compile(r"(?:^|[\s;&|(/])brain\s")


def reaches_brain(data):
    """For a session away from its brain (AWAY): whether this call reaches into it.

    A file tool, when the file it names is in the brain by its real path. A shell command, when its shell
    stands in the brain, it runs `brain`, or it names the brain's folder, as a full path or from ~. Best-effort
    for the shell, as the walls are: a path built in a variable is not seen.
    """
    args = data.get("tool_input")
    args = args if isinstance(args, dict) else {}
    if data.get("tool_name") == "Bash":
        command = fold(str(args.get("command", "")))
        home = os.path.expanduser("~")
        named = [ROOT] + (["~" + ROOT[len(home):]] if within(ROOT, home) else [])
        return (within(shell_folder(data), ROOT) or bool(BRAIN_COMMAND.search(command))
                or any(fold(name) in command for name in named))
    path = str(args.get("file_path") or args.get("notebook_path") or "")
    return bool(path) and within(full_path(path), ROOT)


def call():
    """The tool call on stdin, or None: not in a brain, a call away from the brain that does not reach it,
    or not a call that can be read."""
    if not is_brain(ROOT):
        return None  # the plugin may be enabled in other projects
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return None  # input it cannot read is not a reason to stop a write
    if not isinstance(data, dict):
        return None
    return None if AWAY and not reaches_brain(data) else data


def main(*walls):
    """Run as a hook: put the call on stdin to these walls and answer Claude Code. Exits."""
    data = call()
    sys.exit(settle(judge(walls, data)) if data is not None else 0)
