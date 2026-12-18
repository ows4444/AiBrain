---
name: focus
description: >-
  Create a project in prefrontal/ with one measurable goal, or report where one stands. Use for /focus, "create a project", "set up X", "where does X stand". Not for one-off tasks.
argument-hint: "<project> [scope | status]"
---

# Focus

Focus on the project in $ARGUMENTS: create it if new, otherwise scope or report status as asked.

Working memory holds about four things and the prefrontal cortex inhibits the
rest. A project gives the agent one goal instead of the owner's whole life.

## Core rule

One goal per project, measurable, with a date. At most four active items in
its `## Current state`. Three goals are three projects; work that ends this
week is a task, not a project.

## Reads

- the project's own folder (its page, `inputs/`, `outputs/`, `feedback/`), its specs, and `brain introspect --projects`
- for a scope, the concept pages `brain recall` gives for the project
- **Not** other projects' folders, nor `senses/`

## Modes

**Create.** Interview if needed: what it produces, for whom, by when, the
agent's role and what it must not do. Copy `${CLAUDE_PLUGIN_ROOT}/templates/project/` to
`prefrontal/<name>/` (lowercase-hyphenated, and not a name an existing page
answers to: `brain check` fails on a clash, and links would reach the wrong page) and fill its `CLAUDE.md`,
frontmatter included (`goal:`, `due:`, `status: active`). Link the concept
pages it depends on as wikilinks: that keeps them from fading. Under Goals
in `OWNER.md`, link it from the goal it serves
(`- <goal> by <date> -> [[<name>]]`), adding the goal if it is new, and log
`brain log focus <project> --result "created prefrontal/<name>/"`.

**Plan.** The steps go under `## Plan` (a date on the heading is when it
started): `- [ ] <what> ^<id>`, in the order of work, each id one lowercase
word no other step there has. Under a step the owner may write checks, one
an indented line, that close it when all of them hold:
`- exists: <path>`, `- contains: <path> "<text>"`, `- commit: "<text>"`,
`- status: [[page]] <value>`, and `- run: <command>`, which the brain runs
in the project's code (`repo:` on the project page, else its folder) and
records in hippocampus/runs.md with the commit it ran on. Paths are read
from the project's folder. A step may also say what it is: `- risk: low |
medium | high | critical`, `- autonomy: hitl | hotl | auto`, and `- spec:
[[page]]`, the spec it serves (a spec page in cortex/specs/, its criteria in
the EARS form: `When <event>, the system shall <response>`).
`run:` lines and `repo:` are the owner's to write, and only they lower a
risk or loosen an autonomy: a wall refuses you. Propose them; you may raise
a risk or tighten an autonomy, and add steps.
Never tick a box by hand and never close a step on your own sense that the
work is done: `brain step check` closes what the checks show, and `brain
step done <project> <id>` only when the owner says a low or medium step is
done (it refuses one whose `run:` checks do not pass on the code as it is
now). A step of high or critical risk, or hitl, closes only by the owner's
`brain approve step <project> <id>`: ask them in a question box naming it,
and run it on their yes (a `--force` past its gate stays theirs to type).
A `run:` line is added by `brain step run <project> <id> "<command>"`, on the
owner's yes in a question box naming that command.

**Spec.** For work that needs one, draft it with `brain new spec --title
"<what>"`: `project: "[[<name>]]"`, `## Intent`, then `## Criteria`, one
EARS line each with an id (`^c1`), and the accepted decisions it must not
contradict under `## Decisions`. It stays `draft` until the owner approves
it: ask in a question box naming `brain approve spec <name>`, and run it on
their yes (a wall refuses you setting the status yourself); then its criteria are frozen, and a change is a new
draft spec that supersedes it. Link it from the steps that serve it, `- spec: [[page]]`.

**Link.** When the project has code, ask in a question box naming `brain link <name> <folder>`; on yes, run it. It sets
`repo:`, and sessions opened in that folder start with the project's brief, are guarded by the
brain's walls, and (with `linked` allowed) leave a note in inbox/ when they end. There, /implement
does one step, and /signoff prepares a step that is the owner's to close.

**Scope.** Find the concept pages relevant to the project, save a briefing
(cited, with gaps named) to its `inputs/`, so work can continue inside the
project folder alone.

In every mode, log `brain log recall "focus <project>" --pages <page> ...` for
the concept pages read, even if none (leave `--pages` out: it writes `-> none`);
the recall hook checks for it.

**Status.** `brain introspect --projects` for its pages, decisions,
feedback files and steps, and `brain next` for the next step and whether the
plan has stalled; `brain step check` first, to close what its checks show.
Report goal, done, in progress, blocked, stale; compare
`outputs/` against `feedback/`, and the decisions that name the project
against their outcomes. A decision due for review is part of the status.
Set `status: done` when the goal is met, so its pages stop counting as in use.

## Output

```
Project: <name> | Goal: <outcome, date>
Depends on: <concept pages>
Active: <up to four items>
```

`feedback/` is the folder people skip and the one that makes the system
improve. No idea what goes in it usually means the goal is not measurable yet.
