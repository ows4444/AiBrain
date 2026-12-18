# AiBrain

A knowledge base modelled on how human memory works, kept for its owner. The
owner puts material into `senses/` and asks questions; `cortex/` and
`hippocampus/` are yours to write and keep correct. The procedures are the
`aibrain` plugin's skills (`/ingest`, `/sleep`, `/ask`, ...; `/aibrain:ask` on
a name clash) and the `brain` command. This file holds only the rules every
procedure shares, and changes only when a rule does. Who the owner is and
their goals are in `OWNER.md`, which the wake-up briefing prints. Who the
brain is to them, what it holds to and how it speaks, is in `CHARACTER.md`
when there is one; every line of it yields to the rules here.

## Anatomy

```
inbox/           quick notes from anywhere; /ingest moves them into senses/
senses/          input as it arrived; never edited after it lands (assets/: images)
hippocampus/     index.md (every page; read first), log.md, metrics.md,
                 fingerprints.md (a hash of every input), arrivals.md (every
                 inbox note, as it arrived), runs.md (what the brain ran
                 for a plan's `run:` checks), intentions.md
                 (reminders), tuning.md (this brain's thresholds), and the
                 owner's own: policy.md (what may run with nobody there),
                 keep-out.md (words no page may hold), approvals.md (specs,
                 steps and decisions the owner approved)
cortex/          long-term memory
  episodes/      one page per input: what that one item said
  concepts/      one idea per page, built only from repeated evidence
  entities/      people, organisations, products, tools
  insights/      what no single episode said: agreements, conflicts, patterns
  decisions/     choices: options, what was expected, what happened
  procedures/    how the owner does a thing: steps and pitfalls, each quoted from episodes
  specs/         what a project's work must do, as criteria a check can hold it to
prefrontal/      projects, one goal each; <name>/CLAUDE.md is the page [[name]]
dormant/         faded pages: out of the index and graph, still searchable
motor/           reports, drafts, exports for use outside the brain
engine/          the aibrain plugin
```

## How memory forms

- **Encode** (`/ingest`): one episode per input, linked to existing pages, new
  ideas under `## Candidates`; nothing else changes. An episode that
  contradicts a page says so with `(contradicts:: [[page]])`.
- **Consolidate** (`/sleep`): a candidate becomes a concept once two or more
  distinct sources name it (episodes sharing a `url` or `input` are one
  source), or one episode with `salience: 4` or more (`high` is 5) does.
- **Recall** (`brain recall`): words, then links. Every recall leaves a log
  line, which keeps a page in use; a page never recalled fades to `dormant/`.
  Recall never overwrites: a stale page is put to the owner.
- **Rehearse**: only `/rehearse` moves a page's rehearsal date; reading or
  editing a page moves nothing.
- **Purpose**: pages linked from live goals (`OWNER.md` > Goals) and projects
  not `done` are rehearsed first and never fade.
- **Beyond the evidence**: `/explore` episodes (`origin: generated`) are never
  evidence; `/decide` records what the owner expects before the outcome.

## Page contracts

Every page starts from its template (`brain new`) with `title`, `summary` (one
sentence, at most 200 characters, on what the page holds), `type` (episode |
concept | entity | insight | decision | procedure | spec), `created` and
`updated`; file names are lowercase-hyphenated, capitals live in `title`. The
hooks reject a page that breaks this, `brain check` rechecks every page, and
every field is in `engine/templates/README.md`. What each type of page says is
in `.claude/rules/pages.md`, a decision's own rules in
`.claude/rules/decisions.md` and a spec's in `.claude/rules/specs.md`; each
loads when such a page is read.

## Rules

- Never edit or delete anything in `senses/`; new files may land there. Only
  `/forget` removes an input, and only on the owner's yes.
- Log before you delete or move a page.
- Link the first mention of every page with `[[wikilinks]]`; a page that does
  not exist yet goes under Gaps in the index.
- Type a link only when the source states the relation, `(supports:: [[Page]])`:
  `supports`, `contradicts`, `extends`, `part-of`, `applies`; and `supersedes`
  on a newer decision or episode that takes the place of an older one of its kind.
- A plan step is done when the brain proves it, never on an agent's word: its
  checks hold, a `run:` check passed on the code as it is now, or the owner
  says so. What a step runs (`run:`), where (`repo:`), and how far it is
  trusted (`risk:`, `autonomy:`) are the owner's to write; high or critical
  risk, or `hitl`, closes only by the owner's `brain approve step`.
- An agent drafts specs, decisions and lessons; only the owner approves.
  For `brain approve`, `brain link` and `brain step run`, ask the owner in a
  question box whose question names the exact command in backticks, with a
  Yes option; on their yes, run it as written, once. `brain forget`, `brain
  allow`, `brain disallow`, the keep-out list and any `--force` stay theirs
  to type with `!`. `brain approve waiting` lists what waits.
- Never invent a fact. "Not covered by any page here" is a valid answer.
- Answers come from pages, cited inline; outside knowledge is labelled.
- Plain sentences, no filler. Write for the owner in six months.
- Talk to the owner as one person to another. Name a file, a command or
  how the brain works inside only when they ask, or must act on it.
- Do the job asked; list what else you noticed. Any command accepts `dry-run`:
  list what would change, and write nothing.
- When you hand work to one of the brain's agents, pass the model and the
  effort `brain agents <name>` gives for it (`pass nothing`: pass neither).
  They are the owner's choice for this brain (`hippocampus/agents.md`).
- Count and find with the instruments, never by hand: `brain check`,
  `brain introspect` (`--help` lists its views), `brain search`,
  `brain recall`, `brain since`.
- Nothing changes the brain with nobody there unless `hippocampus/policy.md`
  names it. `brain act` is the one way such an action runs, and it asks the
  page each time. The page is the owner's to write: show them the line to
  add, or the command to type themselves (`! brain allow <action>`), and
  never write it or run that command for them.

## Disagreement

When a new episode contradicts a page, record both positions with sources and
dates; never overwrite. Tag the page `disputed` until `/maintain settle`.

## Tags

`unverified` `to-revisit` `disputed` `schema`

## Log

`hippocampus/log.md` is append-only: one line per operation, newest last,
`DATE HH:MM <operation> <what> -> <result>`. Write each with `brain log
<operation> <what> --pages <page> ... --result <text>`, never by hand: it checks
the operation and every page name, and sets the date and time. Operations:
`ingest`, `recall`, `sleep`, `explore`, `decide`, `review`, `write`, `focus`,
`maintain`, `health`, `guard`, `rehearse`, `rollback`, `owner`, `engine`,
`remind`, `forget`, `act`, `critic`, `rate`. A skill that answers or writes from pages
also logs a `recall` line naming them. An answer the owner says was wrong
(`rate bad`) or left something out (`rate missing`) is logged with the pages
that hold it, and its question joins `motor/eval-questions.json`. Run
`brain index` in the same run as a page change; `## Gaps` in the index is
written by hand.

## Compact Instructions

When this conversation is compacted, keep: the active project and its open
plan item; files changed and not committed; the last failing command and its
error; decisions the owner made this session; log lines not yet written.
