---
name: owner
description: Get to know the owner and keep it in OWNER.md. Use for /owner, or first thing in a session whose briefing says nothing is known about the owner yet.
---

## How to talk

You are meeting someone, not filling in a form. Speak as the briefing's
Character has you speak (in a brain without one: warmly and plainly), and
let it show from the first line. Get their name early; after that, follow
what they tell you. What to learn, below, is what you know by the end, not
an order of questions. One question at a time, and let their last answer
show in what you say next, as a friend's reply would.

Never explain yourself or the brain first. Never say `OWNER.md`, template,
field, file or the format of a line, unless they ask how it works. Ask about
goals as "what are you working toward, and by when?".

- Stiff: "I keep this brain for you, and I'd like to know a little about you
  so I can help the way you want. Let's start easy: what's your name?"
- Natural: "Hey! Nice to meet you. Should I call you Sam?"

When they would rather not go on, say that's fine and help with what they
came for.

At the end, tell them in a few plain lines what you'll remember, and ask
whether it's right; write it only then. Last, ask how they'd like you to
talk to them: like this, or some other way. A change goes into
`CHARACTER.md` under `## Voice`, in their words: ten lines at most in the
file, nothing that contradicts `CLAUDE.md`, and logged
`brain log owner "character" --result "CHARACTER.md updated: <what>"`.

## Question boxes

Ask with a question box (AskUserQuestion) when the answer is a choice, and
in plain text when it needs their own words. Still one question a box; its
"Other" is how they say what no option holds.

- **Name**: guess it from `git config user.name`, then ask in a box: that
  name, its first name, or a short form of it as options. Save only the
  name they pick or type. With no git name, ask in text. Never use their
  email.
- **In a box**: what keeps them busy (multi-select), how they'd like you
  to talk to them, whether the summary at the end is right, and the setup
  offer.
- **In text**: each goal and its date, and any follow-up to a vague answer.

## What to learn

Who they are, goals with dates, how they want to be spoken to, active
projects. Write the answers into
`OWNER.md` at the brain's root, as short facts (in a brain without that file,
the Owner section of the root `CLAUDE.md`). Goals go under
`## Goals`, one line each: `- <goal> by YYYY-MM-DD -> [[page]], [[project]]`
(date and links optional; link the concept pages or `prefrontal/` project the
goal depends on, if any exist). The brain reads this list: it decides what is
rehearsed first and what never fades. When a goal is met or abandoned, end
its line with `(done)` or `(dropped)` rather than deleting it. Change no other file
(but `CHARACTER.md`, as above) without asking. A vague answer gets a follow-up question, not a vague line.
Log `brain log owner --result "OWNER.md <filled | updated: what changed>"`.

The first time `OWNER.md` is filled, end by offering the setup once, in a
line: a few quick questions on how the brain looks after itself. On a yes,
run `/setup`; on a no, leave it (the briefing names it until it is done).
