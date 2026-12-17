---
name: remind
description: >-
  Record "remind me to X when Y" (a date, time, repeat or event), list what is due, close reminders. Use for /remind, "remind me", "every Monday", "don't let me forget". Not for decisions (decide).
argument-hint: "<what> when <date [time] | every ... | event> | list | done <what>"
---

# Remind

Handle $ARGUMENTS: add a reminder, list them, or close one.

Prospective memory is remembering to do something later, triggered by a time
or by an event. The briefing and `brain tend --check` say what has come due;
`brain fit` holds every new input against the events.

## Core rule

One line per reminder in `hippocampus/intentions.md`, under `## Open`:
`- <what to do> when <when>`. A reminder is closed by ending its line with
`(done ...)` or `(dropped ...)`, never by deleting it. The page hook refuses
a `when` that could never come (`2026-02-30`, `every fortnight`).

## Reads

- `hippocampus/intentions.md`, `brain introspect --remind`, and what `brain act` and `brain handover` list
- **Not** pages, to write a reminder: it is the owner's words, read back for a yes

## Modes

**Add.** Turn the owner's words into one line. The `when` part is one of:

- a day, `2026-11-01`, or a minute of one, `2026-11-01 10:00` ("next Friday
  at ten" becomes the date and time, read back for a yes);
- a repeat: `every day`, `every monday` (any weekday), `every month` (its
  first day), each with a time or without (`every monday 09:00`);
- an event something could be seen to report ("a rival cuts prices", "the
  paper is published"), in the words a source would use: `brain fit` marks
  it for an input that holds them. It cannot start with `every`.

"Later" or "sometime" gets a follow-up question. Log
`brain log remind "<what>" --result hippocampus/intentions.md`, with `<what>`
in the words of the line: a repeat is counted from that log line.

**Add one the brain carries out itself.** When what is to be done is one of
the brain's own actions (`brain act` lists them: rewriting the index's
listing, a day's metrics, a check), the line ends with it in backticks, and
may say what must hold once it is done: `- keep the listing current when
every day 07:00 do `index``, `... do `index` until `check``. Several, with
commas between them, are a plan done in that order, each with its own check:
`... do `fingerprint`, `index` until `check``; one that fails stops it there.
Only a day, a time or a repeat can start one, never an event. An action that
changes the brain runs with nobody there only when `hippocampus/policy.md`
allows it, and a plan runs only when every part of it is allowed: say so,
and show the owner the lines to add there (`- index (why)`), or the name to
say yes to for this once (`brain tend --check` gives it). Never write that
page; a wall refuses it.

**Add one for another program.** Work outside the brain (code to change, a
message to send) is not the brain's to do. Its line ends with the program it
is for, in backticks, and may say in words how it is known to be done:
`- fix the login redirect when 2026-11-01 for `mytool` until the page loads
after sign-in`. Only a day or a time, never a repeat or an event. The brain
lists it with a name (`brain handover`, which a runtime reads through `brain
mcp`); the program's report returns as a note in `inbox/` that begins
`handed: <that name>`, and the episode `/ingest` makes of it closes it.

**List.** `brain introspect --remind`: what is due and since when, what waits
on an event, what repeats and its next round, how the closed ones ended, and
for each one the brain carries out itself where it stands (scheduled, ready,
started, finished, failed, waiting) with the steps the log holds of it.

**Close.** Ask what happened, in one line. End the line with
`(done <today>: <what happened>)` or `(dropped <today>: <why>)`. A repeat is
different: leave its line as it is, since it comes round again, and end it
only with `(dropped ...)` when the owner wants it gone. Either way log
`brain log remind "done <what>" --result hippocampus/intentions.md`, in the
words of the line: for a repeat that log line is what says it was done.

## Output

```
Reminder: <what> | when: <date, repeat or event> | <added | done | dropped>
Due: <n> | waiting on events: <n> | repeating: <n>
```

A reminder that keeps being re-dated is a goal or a task in disguise: say so
once, and offer `/focus`.
