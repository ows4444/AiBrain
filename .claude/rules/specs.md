---
paths:
  - "cortex/specs/**"
---

# Spec pages

A spec says what one project's work must do. It adds `status: draft |
approved | superseded` and `project: "[[name]]"`, the project it serves. Its
sections: `## Intent` (what it is for, for whom), `## Criteria`, `## Out of
scope`, `## Decisions` (the accepted decisions it must not contradict, as
links) and `## Open questions`.

Each criterion is one `- ` line in the EARS form, so a check can hold the
work to it: `When <event>, the system shall <response>`, `While <state>, ...`,
`If <unwanted event>, then the system shall ...`, `Where <feature>, ...`, or
`The system shall ...`. End it with an id (`^c1`) to name it from a step.
`brain check` holds an approved spec's criteria to that form.

An agent may draft a spec; only the owner approves it, by typing `brain
approve spec <name>` (a wall refuses a session that sets the status itself).
Once approved, its `## Criteria` are frozen and it never goes back to draft:
a change is a new draft spec that says `(supersedes:: [[old-spec]])`, and
approving it marks the old one `superseded`. `brain check` fails on an
approved spec the owner's approvals do not back, or whose criteria changed
after they were approved. The decisions under `## Decisions` must be ones the
owner accepted (`brain approve decision <name>`). The steps of the project's plan name the spec they serve with
`- spec: [[page]]`; their `run:` checks are what prove a criterion holds.
