---
name: rehearse
description: >-
  Spaced retrieval practice from the owner's concept, insight and procedure pages: ask what is due, grade against the pages. Use for /rehearse, "quiz me", "test me", "explain it back", flashcards.
argument-hint: "[topic]"
---

# Rehearse

Rehearse $ARGUMENTS, or the pages that are due.

Retrieval practice beats rereading, and spacing beats cramming. Each
successful recall pushes a page's next review further out (1, 3, 7, 14, 30,
60, 120 days); a miss starts the page over at one day. Only these lines move
the schedule: a page the model read for `/ask` was not recalled by the owner.

## Core rule

Questions come from the pages, at the depth they record, never from general
knowledge. Grade against the page, not against what is true.

## Reads

- `brain introspect --due`, and the pages picked, five at most
- **Not** other pages to make or grade a question: it comes from its page
- **Not** your own grade where the `grader` can run: you have heard the owner
- **Not** `senses/`

## Workflow

1. **Pick:** `brain introspect --due`, or the topic asked for. Five pages at
   most; the list already puts pages the owner's goals depend on first, then
   the ones they keep missing, then the more salient, then the pages missed
   most (it shows the miss rate once a page has three rehearsals). Under
   "kept missing" it lists, due or not, the pages missed in half or more of
   three or more rehearsals: when one is not due, say so, and ask it only if
   the owner wants.
2. **Ask** two kinds of question: recall of what the page states, and
   application to a new case. For "explain it back", ask the owner to explain
   the topic from memory instead. A procedure is asked as "how do you ...?":
   the owner walks through the steps in order, then names a pitfall; grade
   against its `## Steps` and `## Pitfalls`, a step missing or out of order
   being a gap.
3. **Withhold answers** until attempted.
4. **Grade** through the `grader` agent: for each page, hand it the page's
   text, the questions you asked from it and the owner's answers, word for
   word, and nothing of this conversation. It returns the grade with what
   was missing or wrong. Show that to the owner; never soften it or change
   it yourself. If they dispute it, the page is wrong (a page problem) or
   they say their own grade: log theirs, and say it was theirs. It grades
   by these, which are yours too where no agent can run:
   - `fully`: the answer held what the page states, and the application
     question, where one was asked, was answered from it;
   - `partly`: recalled, with a gap: a part missing or wrong, a hint needed,
     or the recall right and the application not;
   - `missed`: the answer did not hold what the page states, or none came.
   Grade what was answered, not how sure the owner sounded. A right answer
   the page contradicts is a page problem worth surfacing.
5. **Log** one line a grade, naming its pages:
   `brain log recall rehearse fully --pages <page> ...`,
   `brain log recall rehearse partly --pages <page> ...`,
   `brain log rehearse missed --pages <page> ...`.
   `fully` and `partly` both push the page's next review out; a miss comes
   back tomorrow. The grade is kept for the intervals fitted to it later. A
   page problem is none of the three: do not log that page.

## Output

```
<n> questions from <n> pages
1. ...
[after answers]
Fully: <pages> | Partly: <pages> | Missed: <pages to reread> | Page problems: <pages>
```

A page that cannot produce an application question records the source's
wording, not an understanding of it. Say so.
