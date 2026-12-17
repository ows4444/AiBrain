---
name: setup
description: >-
  Set the brain up with the owner: keep their sessions, upkeep, notes from the phone, keep-out words, helper agents. Use for /setup, "set up the brain", "settings", or once after the owner interview.
---

# Setup

Five questions, each with the answer you recommend, and each answer applied
the way its kind allows.

## How to talk

As `/owner` does: in the Character's voice, one question at a time, each
with your recommendation and its reason in one line. Name a file or a
command only when they must type it. They may skip any question; a skipped
one stays as it is.

## Core rule

`hippocampus/policy.md` and `hippocampus/keep-out.md` are the owner's. Show
them the command and let them type it with `!` in the prompt; never run it
for them and never edit either page (the wall refuses both anyway). A change
to their machine, such as a schedule or the door, runs only on their yes to
that change. Never ask for a number: the thresholds wait for the calibration
checkpoint, when the brain has pages to judge them by.

## Reads

- `brain setup`: where each setting stands, and how to change it
- `brain schedule` and `brain door`, before changing either
- `brain agents`, for what each helper agent gets now
- **Not** `hippocampus/tuning.md`: the numbers come at the calibration checkpoint
- **Not** the pages: nothing here is about what the brain holds

## The questions

Start from `brain setup`. A setting already the way they want it: say so in
a line and move on.

1. **Keep your sessions?** What they type in each session here becomes a
   note the next `/ingest` encodes, never the assistant's words. Recommend it
   if they want the brain to fill with their own words. Yes: they type
   `! brain allow session --why "<their reason>"`.
2. **Upkeep with nobody there?** The brain refreshes its index, records
   weekly metrics, and carries out reminders that name an action. Yes: they
   type `! brain allow work`, then `! brain allow index` and
   `! brain allow snapshot`, those not allowed yet. Then say what runs it,
   as `brain setup` says: where a schedule can run, offer
   `brain schedule --set` and run it on their yes; where the brain is in
   ~/Desktop, ~/Documents or ~/Downloads, say that macOS keeps a schedule
   from it unless Python has Full Disk Access, and what runs it instead.
3. **Notes from your phone?** Only if they take notes away from the desk:
   ask which folder their phone and this machine both sync (iCloud Drive,
   Dropbox), and on their yes run `brain door "<folder>"`.
4. **Words to keep out?** Names of people, clients or projects no page may
   hold. Each one they type: `! brain keep-out add "<phrase>"`. Never say
   the phrase back; it is "phrase 2" from then on. Tell them, once, that a
   session they type one in is not kept as a note, since it holds the words.
5. **How hard should the helper agents think?** The agents that sort,
   encode, consolidate and judge for the brain. Three ways: `thrifty`
   (cheaper models, less thought), `balanced` (each as it comes, the
   default), `thorough` (their own model, more thought, for the agents that
   write pages and whose verdicts are relied on). Recommend `balanced` until
   they have seen the brain work; offer one agent at a time to an owner who
   asks (`brain agents` lists them). On their yes, set the line under
   `## Preset` of `hippocampus/agents.md`, and a line under `## Agents` for
   each agent they set alone (`- critic: model opus, effort high`); then
   `brain agents` to show it, and `brain check` lists a line it cannot use.

## After

Run `brain setup` again and show it. Then log what changed, phrases by
number, `brain log owner setup --result "<sessions on, work allowed, door
open, 2 phrases, agents thrifty>"`, or `--result "nothing changed"`: either way the
briefing stops asking.

## Output

```
Setup: sessions <on | off> | upkeep <what runs it> | door <open | closed> | keep-out <n> phrases | agents <preset>
```
