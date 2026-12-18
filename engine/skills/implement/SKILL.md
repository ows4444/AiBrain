---
name: implement
description: >-
  Do one step of a project's plan in its linked code, against its spec, until its `run:` checks pass, leaving proof and lessons. Use for /implement, "work on step X".
argument-hint: "[project] [step id]"
---

# Implement

Implement $ARGUMENTS: one step of a project's plan, the one named, or the
next open one (`brain next`).

A step is done when the brain can show it, not when the work feels
finished. This skill does the work and leaves the proof where the brain
reads it; closing a step that is the owner's stays theirs.

## Core rule

One step at a time. The checks under it decide when it is done, and only the
owner writes them: never add, change or remove a `run:` line, `repo:`, or
lower a `risk:` or loosen an `autonomy:` (the walls refuse it anyway). A check
that is wrong is a finding: say why, and propose the line for the owner to
write.

## Reads

- the project's brief (given at the start of a session in its code), its page and step, the spec it serves
- the code the step touches, and the pages the brief names as lessons and pitfalls
- **Not** other projects, and not the rest of the brain unless the step needs it (`brain recall`)

## Workflow

1. **Pick the step** and read it whole: its checks, risk, autonomy and spec.
   Work in the folder the project page's `repo:` names; with none, ask the
   owner in a question box to link it (`brain link <project> <folder>`).
2. **Need a spec?** A step that changes behaviour and serves no approved spec:
   draft one (`brain new spec`, criteria in the EARS form, as /focus does),
   show it, and ask the owner in a question box naming `brain approve spec
   <name>`; run it on their yes. A draft is never treated as agreed.
3. **Do the work** against the spec's criteria, and only them. Keep the
   change small enough to read. Something the step needs that no criterion
   says is a question for the owner, not a decision to make here.
4. **Prove it.** `brain step check` runs the `run:` checks on the code as it
   is now; fix and run again until they pass. A step with no `run:` check
   that should have one: propose it. Never weaken a test to make it pass.
5. **Flag what is worth keeping**, each on a line of its own as you go:
   `LESSON:`, `PITFALL:`, `CONSTRAINT:` or `DECISION:` and one sentence. The
   session note carries them to the brain as your claims.
6. **Hand over.** A low or medium step closes when its checks hold
   (`brain step check` says so). A high or critical one, or hitl: run
   /signoff, and leave the approval to the owner.
7. **Log** what was read: `brain log recall "implement <project> <id>"
   --pages <project> <spec>`.
