---
name: write
description: >-
  Produce a piece for outside the brain from its pages: outline, draft, cited report or handoff, saved to motor/. Use for /write, "draft", "write an article", "research report on". Not for quick answers
argument-hint: "[outline | draft | report | handoff] <topic>"
---

# Express

Write $ARGUMENTS: an outline unless a draft, report or handoff is asked for. Name the gaps before writing. Save to `motor/`.

The research is already done, cited and connected. What is left is the
argument, and that part stays the owner's.

## Core rule

Every point traces to a page. Never introduce a number or quote with no page
behind it. Say plainly what the brain does not cover.

## Reads

- the pages `brain recall` and `brain search` find on the topic, and the pages each paragraph cites, for `brain ground`
- **Not** `senses/` or `dormant/`: a piece rests on pages, and what is on none is outside knowledge, labelled

## Workflow

1. **Inventory:** which pages cover this, what is thin, what is missing. If
   coverage is under half the question, say so at the top. Report the gaps
   before writing, so the owner can encode more first.
2. **Surface disagreements.** They are where the owner has something to say.
3. **Check the claims** the piece will lean on, before building it: list
   them under `Claims to check`, each with one status word:
   - `verified`: a page shows it from a primary source (the study or the
     document itself, not a post about it: `relays:` marks those), or the
     owner saw it, `(owner, DATE)`;
   - `a source's account`: a page records it only as what one source said;
   - `not checked`: no page shows it was checked;
   - `needs the owner`: only the owner can say.
   Only a `verified` claim is stated as fact in the piece's key lines (its
   angle, its conclusions); any other is said with its status ("one source
   reports"), or left out.
4. **Build** in the mode asked, with `Claims to check` in an outline or a
   report, and at its end `Open`, in two parts: `the sources do not say`
   (what an input could answer: encode one first) and `yours to decide` (the
   angle, what to leave out, who it is for). Never fill either part yourself.
   The modes:
   - outline: angle (what this argues that no single page does), points each
     tied to pages, weak points (one source, self-reported, `unverified`).
   - draft: only when asked, labelled a first pass to rewrite in their voice.
   - report: question / what the brain covers / where sources disagree / what
     could not be established / what would change this / pages read.
   - handoff: goal, state, decisions and why, open questions, where things live.
5. **Save** to `motor/`, then **check it**, every time: `brain ground
   motor/<file>` lists each link that reaches no page and each number or
   quotation that is on none of the pages its paragraph cites. For each line
   it lists: cite the page it is on, label the sentence outside knowledge,
   or take it out; run it again until it lists nothing. It reads digits and
   quotation marks, not meaning: when a line it lists is sound (the page
   gives the number in other words), say so to the owner; do not reword the
   piece to slip past it. Offer to encode the finished piece back as an
   episode by the owner.
6. **Log** `brain log write "<mode> <topic>" --result motor/<file>` and
   `brain log recall "write <topic>" --pages <page> ...` for the pages the piece
   rests on. Pages used for writing are recalled pages; without the line they
   look unused and drift toward `dormant/`.

## Calibration

If every point comes from one page, this is a summary of that page; say so.
A report whose claims cannot be checked is worth less than a short one that can.
