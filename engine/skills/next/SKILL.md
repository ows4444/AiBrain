---
name: next
disable-model-invocation: true
description: Do the one thing the brain most needs now - what waits on the owner first, then the queues, then the next plan step; say what comes after
argument-hint: "[dry-run]"
---

# Next

One word for the owner, so they need not remember which skill fits. Find the
one thing that most needs doing, do it through the skill that owns it, and
name what comes after.

## Core rule

This picks; it adds no rule of its own. The skill it hands to runs as written,
and whatever needs the owner's yes there still does. It never rehearses,
approves or settles for the owner: for those it asks, in a question box, and
starts the skill only on their yes.

## Reads

- `brain tend --check --json`, `brain approve waiting --json` and `brain next`
- **Not** any page: the skill it hands to reads what it needs

## Steps

1. **Look.** Run the three commands. With `dry-run`, list what waits in the
   order below and stop.
2. **Pick** the first that holds anything, in this order:

   | What waits                              | Hand to                        |
   |-----------------------------------------|--------------------------------|
   | `judged` (a run judged fail)            | `/rollback`, asked first       |
   | approvals (`brain approve waiting`)     | `/signoff` for a step; else show it and ask, as CLAUDE.md says for `brain approve` |
   | `reminders`                             | `/remind list`                 |
   | `senses`, `inbox` or `sleep`            | `/tend`                        |
   | `contradictions`                        | `/maintain settle`, asked first |
   | `review` or `revisit`                   | `/review-decision`             |
   | `late` or `at_risk`                     | `/focus <project>`             |
   | `rehearse`                              | `/rehearse`, asked first       |
   | `reflect`                               | `/reflect save`                |
   | `proposals`                             | `/maintain`, asked first       |
   | `eval`, `thin` or `gaps`                | `/health`                      |
   | `stalled`, or a plan step open in `brain next` | `/implement <project> <step>`, asked first |

   "Asked first": one question box naming the thing and the skill, Yes and
   Not now. On Not now, take the next row.
3. **Do** it: run that skill in this session, as its own steps say.
4. **Close** with one line on what comes next: the next row that holds
   anything, or "Nothing else waits."

Nothing in any row: say "Nothing waits." and stop.

This skill writes no log line: the skill it hands to writes its own.

## Output

```
Now: <what it did, in one line>
Next: <the next thing that waits, and the word to type> | Nothing else waits.
```
