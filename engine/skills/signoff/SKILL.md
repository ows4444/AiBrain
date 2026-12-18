---
name: signoff
description: >-
  Prepare a plan step for the owner's approval: fresh checks, a clean-context verdict against its spec, the risks and the command to type. Use for /signoff, "ready for review".
argument-hint: "<project> <step id>"
---

# Sign-off

Prepare $ARGUMENTS for the owner's approval: a project and one step of its plan.

The owner approves a step by typing `brain approve step`; this skill makes
sure they know what they approve. It proves nothing itself and closes
nothing: the brain's records and a judge that never heard the work argued
for do that.

## Core rule

Never run `brain step done` or a `--force` of any kind, and never edit code or
the plan here. `brain approve step` runs only on the owner's yes in a question
box that names it; a `--force` stays theirs to type with `!`. A step with gaps
is not offered for approval: say what is missing.

## Reads

- the project page, the step, its spec, and `hippocampus/runs.md` for it
- what `brain step check` and the `verifier` agent return
- **Not** the code beyond the change summary: the verifier reads it, in its own context

## Workflow

1. **Run the checks.** `brain step check`, so each `run:` result stands for
   the code as it is now. A low or medium step it closes needs no sign-off:
   say so and stop.
2. **Judge in a clean context.** Hand the project and the step to the
   `verifier` agent, passing the model and the effort `brain agents verifier`
   gives (`pass nothing`: pass neither). Give it the step's name only, never
   your view of the work.
3. **Summarise the change** from the repo the project page's `repo:` names:
   files and lines changed (`git diff --stat`), and the commits.
4. **Report**, in this shape:

   ```
   <project> ^<id>: <text> (risk <r>, <autonomy>)
   Verdict: ready | gaps | can't tell (the verifier's)
   Criteria: <n> proved, <n> shown only, <n> not met (each, one line)
   Checks: <each run: check and its result on this code, the commit>
   Change: <files, lines, commits>
   Risks: <what the verifier found beyond the criteria>
   ```

   On `ready`, ask in a question box: "Approve <project> ^<id>? This runs
   `brain approve step <project> <id>`.", options "Yes, approve it" and "Not
   yet"; on yes, run that command as written. On `gaps` or `can't tell`, ask
   nothing: give what to do instead. Past the gate is the owner's alone: name
   what it would be forced past and the command to type, `! brain approve step
   <project> <id> --force`.
5. **Log** what was read: `brain log recall "signoff <project> <id>" --pages
   <project> <spec>`. The verifier logs its own verdict.
