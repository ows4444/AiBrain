---
title: <Name>
type: project
status: active
goal:
due:
repo:
created:
updated:
---

# Project: <name>

## What this is

One paragraph. What this project produces and for whom.

## The one goal

A single measurable outcome with a date. If there are three goals, this is
three projects.

## Your role

What the agent does here specifically: drafts, reviews, analyses, researches.
Name what it should not do as well, because scope creep inside a project is
what turns a focused assistant back into a general chat window.

## Working rules

- Finished work goes in `outputs/`; results and what actually happened go in
  `feedback/`.
- What format outputs take.
- What to check before calling something done.
- Concept pages this project depends on, each as a wikilink (`[[page]]`).
  These links keep those pages from fading and put them first in
  rehearsal; `brain check` checks them like any other link.

## Plan

The steps, in the order of work: `- [ ] what ^id`, the id one word that no
other step here has. Only the owner, or a check written under a step, closes
it; an agent's word never does. Under a step: its checks (`- exists:`,
`- contains:`, `- commit:`, `- status:`, and `- run: <command>`, run in
`repo:`), and what it is (`- risk: low|medium|high|critical`,
`- autonomy: hitl|hotl|auto`, `- spec: [[page]]`). `run:` lines and `repo:`
are the owner's to write; high or critical risk, or hitl, the owner closes.

- [ ] First step ^first

## Current state

Updated as the project moves. Done, in progress, blocked. At most four active
items: working memory is small, and a fifth item means something should
finish or move out.
