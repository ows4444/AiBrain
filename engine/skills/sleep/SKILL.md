---
name: sleep
description: >-
  Consolidate: replay new episodes into concept and entity pages, write insights, propose fading. Use for /sleep, "consolidate", "link things up". Not for encoding input (ingest) or repairs (maintain).
argument-hint: "[episodes]"
---

# Consolidate (sleep)

Run all four stages on the consolidation queue, or on $ARGUMENTS.

In the brain, slow-wave sleep replays recent episodes into the cortex, REM
sleep integrates and abstracts, and synapses that were not reinforced are
scaled down. Only what recurs becomes general knowledge; one-off detail stays
with its episode. `/sleep` runs the same four stages in order.

## Core rule

A concept page needs two or more distinct sources, or one episode with
`salience: 4` or more (`high` is 5); `brain introspect --queue` shows sources/episodes for each
candidate, and episodes sharing a `url` or `input`, or relaying one piece of work (`relays:`), are one source. A reviewed decision counts as an episode; an
`origin: generated` episode from `/explore` never counts. Interleave: replay episodes oldest first so later evidence
updates earlier pages, never the reverse.

## Reads

- `brain introspect --queue`, each queued episode, and the pages its candidates name
- `brain introspect --links`, `--clusters` and `--dormant`
- **Not** `senses/`: an episode is what its input said, and a gap in it is ingest's to fix
- **Not** consolidated episodes, but as the cited evidence of a page being changed

## Stages

1. **Replay.** Run `brain introspect --queue`. Its prediction errors (new
   episodes that say they contradict a page) come first: each one is a
   Disagreement to record on that page before anything else is added to it.
   For each episode or reviewed decision awaiting consolidation, oldest
   first, and for each of its candidates:
   - a page exists: add what this episode contributes, cite it, update
     `updated:`, link both ways. Where the episode says the idea stops
     holding (a hedge, a condition, an exception, in its source's terms), add
     it under `## Where it stops`, cited; that is the source limiting itself,
     not a disagreement, which goes under `## What argues against it`. A
     contradiction is recorded with both positions (CLAUDE.md >
     Disagreement), the page is tagged `disputed`, and
     the episode links it with `(contradicts:: [[page]])` when it states the
     disagreement. Check insights that link the page: a `## Current position`
     the episode undercuts gets the same treatment.
   - no page, named by two or more sources (or salient): create it with
     `brain new concept --title "<name>"` (an entity: `brain new entity
     --title "<name>" --kind <person | org | product | tool>`), which fills
     the frontmatter from the template; never type it by hand. Fill a new
     concept's `## Where it stops` from the limits its episodes state, or
     write that they state none (`brain check` lists an established concept
     whose section is empty). Concepts start
     `established` with two sources, `emerging` with one salient episode. A concept made from one salient episode
     takes that episode's `salience:` on its own page: the owner's call,
     made on the episode and carried to what it became, so the concept
     never fades either and the mark is there for them to lower. Entities need only one episode; a person's
     page (`kind: person`) takes as its title or an alias the name its sources write under `author:`, which
     is how `brain introspect --people` knows which episodes are theirs. Give the new
     page its `answers:`: up to five short questions it answers, in the words
     the owner would ask them in before knowing its terms, one `  - question`
     per line; a page that later comes to answer something new gains a line.
   - a way of doing something (steps the owner, or a source, follows to get
     one thing done), named by two or more sources (or salient), with no
     procedure yet: `brain new procedure --title "<how to ...>"`. Its steps
     and pitfalls come from those episodes only, each ending with the
     episode's own words, `"..." [[episode]]`; a step no episode states is
     left out (`brain check` lists an uncited one). A procedure that exists
     gains the episode's steps and pitfalls the same way; `emerging` becomes
     `established` with two sources, as a concept does.
   - a lesson from the work (a constraint, lesson, pitfall or failure
     pattern, often from a linked project's session note) that makes or
     joins a page: set `lesson:` to its kind and link the project. When
     every source of it is what an agent noted (`## Flagged by the agent`),
     also set `by: agent` and the `unverified` tag: it counts once the owner
     reviews it (`brain approve page <name>`, on their yes in a question box).
   - otherwise leave it on the episode. Not consolidating is correct here.
     A candidate raised only by generated episodes stays there however many
     explorations name it; once a real episode names it too, link the
     exploration from the new page as where the question was first asked.
   - an `emerging` concept that now has two sources becomes `established`.
   - the episode reports the event a decision's `revisit_if` names
     (`brain introspect --decisions` lists them): tag that decision
     `to-revisit` and link the episode from it under `## Context`. Nothing
     else on the decision changes; `/review-decision` takes it from there.
   Then set the episode's (or decision's) `consolidated:` to today.
2. **Integrate.** Where two episodes disagree, or three describe the same
   pattern, and no insight covers it, write one (`brain new insight --title
   "<what it says>"` creates it in `cortex/insights/`).
   `brain introspect --links` proposes missing links (pages sharing
   neighbours, pages the owner keeps recalling together): add one only where
   the relation is real; a link the owner would not agree with on reading
   both pages is noise. `brain introspect --clusters` lists schema
   candidates, dense clusters of four or more concepts no insight frames:
   propose one insight per cluster, tagged `schema`, that says what the
   concepts have in common and links each; write it on the owner's yes.
3. **Scale down.** Run `brain introspect --dormant` (salience 1-3 already
   stretches how long a page may sit unused). Propose, never perform,
   moving those pages to `dormant/`. On approval: log first, move the file,
   run `brain index` and `brain check`.
4. **Record.** `brain index` (it lists the new pages), then
   `brain log sleep "<n> episodes" --result "<counts>"`. Metric snapshots
   are `/health snapshot`'s job, monthly; a weekly sleep writing them too
   turns the trend into noise.

## Output

```
Replayed: <n> episodes (<range>)
Concepts: <n> new (<n> established, <n> emerging), <n> updated, <n> promoted
Entities: <n> new, <n> updated
Held on episodes: <n> candidates (one source only)
Insights: <n> | links added: <n> | contradictions: <list or none>
Decisions to revisit: <list or none>
Propose: <n> schema pages, <n> links, fading <n> pages (awaiting your yes)
```

## Calibration

More than ten episodes in the queue: hand replay to the `consolidator` agent
ten at a time, report after each batch, and stop for a go-ahead. Stage three's
proposals can come from the `curator` agent.

A sleep that creates a concept for every candidate has skipped the
two-source bar; a sleep that creates none after twenty episodes is probably
missing that candidates share an idea under different names: the queue lists
likely pairs under "possibly one idea twice". Read both; if they are one idea,
count both sources under one name, and if a candidate is part of a page, add
it to that page.
