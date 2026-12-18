---
paths:
  - "cortex/**"
  - "dormant/**"
---

# Memory pages

What each type of page says, beyond the fields `CLAUDE.md` > Page contracts
names and the hooks hold.

- **Episode:** what one source said (this source says X, not X is true), its
  quotations word for word from its input (`brain quotes` checks them). An
  episode from a newer version of a source that replaces an older one says so
  on the new page, `(supersedes:: [[old-episode]])`; the old one is never edited.
- **Entity:** what it is and why it is here.
- **Concept:** one idea, explained for someone who never saw the episodes, and
  where its sources say it stops. `status: emerging` (one salient episode) or
  `established` (two or more distinct sources).
- **Insight:** what no single episode said.
- **Procedure:** how the owner does one thing: `## When to use it`, then
  `## Steps` (numbered, in order) and `## Pitfalls`, each step and pitfall
  ending with the words of a source that shows it, `"..." [[episode]]`, and
  `## Where it stops`. `status: emerging` (one salient episode) or
  `established` (two or more distinct sources), as a concept.
- **Lesson:** a concept, procedure or insight that is a lesson from the work
  carries `lesson: constraint | lesson | pitfall | failure-pattern`. One built
  only on what an agent noted also carries `by: agent` and the `unverified`
  tag until the owner reviews it (`brain approve page`). Every lesson comes
  back to the owner once `reconfirm_days` pass since their last review.
- **Decision:** its fields, its frozen `## Expected` and its line tags are in
  `.claude/rules/decisions.md`.
- **Spec:** what a project's work must do, as criteria a check can hold it
  to; its fields, its frozen `## Criteria` and its EARS form are in
  `.claude/rules/specs.md`.

A page may add `aliases` and at most three `tags`. System types (`index`,
`log`, `metrics`, `fingerprints`, `intentions`, `tuning`, `policy`,
`keep-out`, `agents`, `runs`, `approvals`) belong to their one file in `hippocampus/`, never to a
memory page.
