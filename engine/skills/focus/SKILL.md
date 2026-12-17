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

- the project's own folder (its page, `inputs/`, `outputs/`, `feedback/`) and `brain introspect --projects`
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
an indented line, that close it when all of them hold and run nothing:
`- exists: <path>`, `- contains: <path> "<text>"`, `- commit: "<text>"`,
`- status: [[page]] <value>`. Paths are read from the project's folder.
Never tick a box by hand and never close a step on your own sense that the
work is done: `brain step check` closes what the checks show, and `brain
step done <project> <id>` only when the owner says the step is done.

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
