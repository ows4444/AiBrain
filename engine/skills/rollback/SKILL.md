---
name: rollback
disable-model-invocation: true
description: Show what the last run changed, and undo it on confirmation
---

Find the last run (or $ARGUMENTS) from `hippocampus/log.md` and
`git log`/`git diff`. Show what it changed (the `critic`
agent can judge whether the run met its goal) and stop. On confirmation, revert
only those files: `git restore` if uncommitted, `git revert <commit>` if
committed; never `git reset --hard`. Log
`brain log rollback "<run>" --result "<n> files restored"`, the run named as
its own log line has it up to the arrow (`2026-12-16 11:22 ingest
senses/a.md`), which is also how the critic names it: that closes any failed
verdict on it. Then run `brain check`.
