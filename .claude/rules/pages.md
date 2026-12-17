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
- **Decision:** its fields, its frozen `## Expected` and its line tags are in
  `.claude/rules/decisions.md`.

A page may add `aliases` and at most three `tags`. System types (`index`,
`log`, `metrics`, `fingerprints`, `intentions`, `tuning`, `policy`,
`keep-out`, `agents`) belong to their one file in `hippocampus/`, never to a
memory page.
