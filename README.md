# AiBrain

A personal knowledge base modelled on how human memory works. You drop in
what you read, hear and think; Claude Code turns each item into a linked page,
consolidates repeated ideas into concepts, answers questions from your own
pages with citations, and quizzes you so you keep what matters.

It runs as a Claude Code plugin (`engine/`) over plain Markdown files, so the
whole brain also opens in Obsidian or any editor.

## Requirements

- macOS or Linux
- Python 3.9 or newer (standard library only, no `pip install`)
- git
- [Claude Code](https://claude.com/claude-code) (`claude`)

Optional: `pdftotext` (from poppler) and `tesseract`. With them
`brain extract` turns a PDF or a picture of text into an input without Claude
reading the file; without them Claude reads it, as before.

## Install

```sh
git clone <this-repo> aibrain    # or unzip it
cd aibrain
./install.sh
```

`install.sh` checks the requirements, registers the `aibrain` plugin with
Claude Code, turns on the pre-commit check, links `brain` into
`~/.local/bin`, and runs the engine's tests. Running it again is safe. It
also repairs the plugin: if the `aibrain` marketplace is registered from
another folder (a moved or deleted clone), it is registered again from this
one, and a plugin that is listed but fails to load is reinstalled. It says
installed only once the plugin loads.

| Option          | What it does                                          |
|-----------------|-------------------------------------------------------|
| `--new DIR`     | Also create a fresh, empty brain in `DIR`             |
| `--no-plugin`   | Skip registering the Claude Code plugin               |
| `--no-hook`     | Skip the pre-commit check                             |
| `--no-path`     | Skip linking `brain` into `~/.local/bin`              |

If `~/.local/bin` is not on your PATH, add this to `~/.zshrc`:

```sh
export PATH="$HOME/.local/bin:$PATH"
```

## First steps

```sh
cd aibrain
claude
```

Then, inside Claude Code:

1. `/start`: guided first run. It checks the setup, asks who you are and what
   your goals are, then `/setup` asks five things (keep your sessions, upkeep
   with nobody there, notes from your phone, words to keep out, how hard the
   helper agents think), and it walks
   you through one full cycle. `brain setup` shows where each stands.
2. Put something in: a file in `senses/`, a quick note in `inbox/`, or a URL.
3. `/ingest`: turns it into an episode page linked to what you already have.
4. `/ask <question>`: answers from your pages, citing them.
5. `/sleep` now and then: consolidates episodes into concepts and insights.

## Commands

| Command      | Use it to                                                        |
|--------------|------------------------------------------------------------------|
| `/start`     | Set up and take the first tour                                   |
| `/owner`     | Fill in or update who you are, your goals and projects           |
| `/setup`     | Five questions: keep sessions, upkeep, notes from the phone, keep-out words, helper agents |
| `/character` | Say who the brain is to you: what it holds to and how it speaks  |
| `/ingest`    | Encode new input (files, URLs, PDFs, transcripts, chat exports)  |
| `/capture`   | Keep one line for later: a note in `inbox/`, encoded by `/ingest` |
| `/import`    | Bring an Obsidian vault into `senses/`, one input a note         |
| `/tend`      | Clear the queues in one go: encode, consolidate, check, report   |
| `/next`      | Do the one thing that most needs doing now, and say what comes after |
| `/sleep`     | Consolidate episodes into concepts, entities and insights        |
| `/ask`       | Answer from your pages, with citations                           |
| `/brief`     | One page on a person, project or topic, every line cited         |
| `/feel`      | How a project, goal or page sits in the record, and why          |
| `/rehearse`  | Quiz yourself on what is due                                     |
| `/explore`   | Push an idea past what the brain holds                           |
| `/decide`    | Frame a choice and record what you expect, before the outcome    |
| `/review-decision` | Hold a decision's outcome against what you expected        |
| `/focus`     | Create or check a project with one measurable goal               |
| `/implement` | Do one plan step in its linked code, until its `run:` checks pass |
| `/signoff`   | Prepare a step for your approval: fresh checks, a verdict, the command to type |
| `/write`     | Draft an outline, article, report or brief into `motor/`         |
| `/remind`    | "Remind me to X when Y"                                          |
| `/reflect`   | Weekly review: what was learned, what is unresolved              |
| `/health`    | Health metrics and trends                                        |
| `/maintain`  | Fix links, orphans, duplicates; rename, merge, split             |
| `/guard`     | Scan for secrets, private data and your keep-out words; check what is safe to publish |
| `/export`    | Check chosen pages, then write clean copies to `motor/export/`   |
| `/restore`   | Bring a faded page back from `dormant/`                          |
| `/forget`    | Remove one source: its input, its episodes and every citation    |
| `/commit`    | Check, then commit                                               |
| `/rollback`  | Show and undo what the last run changed                          |

If another plugin uses the same name, prefix it: `/aibrain:ask`.

In Claude Code the brain also keeps a panel beside the chat (`/brain-panel`
opens it): what waits on you, the last things the brain did, and buttons for
Next, Ask and Capture. From the prompt, `ctrl+x a` types `/ask `, `ctrl+x c`
`/capture ` and `ctrl+x n` `/next`. The status line shows a count only when
something needs you.

The `brain` command works in any terminal (`brain --help`):

```sh
brain check           # broken links, schema, index drift
brain search QUERY    # pages by their words
brain recall QUERY    # words, then associations along links; --also "..." adds another wording of the question, --type keeps one kind of page; "last week", "in March" lean toward what came in then; --as-of DATE reads the pages as the last commit on or before DATE held them
brain since 2026-09-01
brain capture "a line" # keep it for later: a note in inbox/, which /ingest encodes
brain door FOLDER     # a synced folder as the way in from the phone: what is saved there comes into inbox/
brain inbox           # what waits in inbox/, sorted: ready, duplicate, credential, not text
brain extract FILE    # a PDF's or an image's text into senses/, if pdftotext or tesseract is installed
brain fetch URL       # a web page cut down to its readable text, saved in senses/
brain chats EXPORT OUT   # a Claude or ChatGPT export, one file per conversation
brain session         # what you typed in this conversation, for `/ingest session`
brain usage           # whether Claude uses the brain: questions that ran recall first, answers that cite a page, notes in its own memory
brain fingerprint     # record a hash of each new input in senses/, so a later edit of one is caught
brain fit senses/FILE # what an input bears on, before it is encoded, and the reasons for a salience; /ingest runs it
brain new TYPE --title TITLE   # a page from its template, frontmatter filled in; `--from senses/FILE` for an episode
brain import obsidian VAULT   # every note of a vault into senses/, once; --dry-run to look first
brain restore PAGE    # bring a faded page back from dormant/; the move is logged
brain forget SOURCE   # what rests on one input; with your yes (`--yes`), remove it and its episodes
brain export PAGE     # clean copies of pages for outside the brain, into motor/export/; `--published` takes the ones marked
brain ground FILE     # a draft: links, numbers and quotations with no page behind them
brain quotes          # each quotation on an episode, found word for word in its input, at the time or page it gives
brain feel            # what the record gives the brain to feel, each feeling with its causes; none is stored
brain character       # who the brain is to you: what CHARACTER.md says it holds to and how it speaks
brain tend --check    # everything that needs you, in one read-only digest
brain act             # the brain's own actions, and which may run with nobody there; `brain act NAME` runs one
brain work            # one round: carry out the reminders that name an action, are due and are allowed; then say what waits
brain drill           # the acting loop on made-up cases: what it did rightly, without leave, twice; run after a change to it
brain schedule        # have this machine run that every few minutes, with no session open
brain howto TASK      # how you do a task: your procedures' steps and pitfalls, each from its sources
brain agents [NAME]   # each helper agent's model and effort here (hippocampus/agents.md), and what a handoff passes
brain setup           # where each setting stands and how to change it; /setup asks and sets them
brain next            # each plan's next open step (## Plan in a project), the stalled plans first
brain step check      # tick each open step whose checks all hold (exists, contains, commit, status, run); `step done P ID` is your word
brain handover        # what is handed to another program and not reported on yet, each with its name
brain mcp             # a read-only MCP server for other programs, and for Claude Code in the brain: search, recall, since, gaps, waiting, character, handed, feel, howto
brain log recall "a question" --pages a-page   # one checked line in the log; skills run it
brain log rate bad "a question" --pages a-page # an answer you say was wrong: logged, and the question joins motor/eval-questions.json
brain index           # rewrite the index's listing from the pages and their summaries
brain resume          # write where the work stands to the active project's process/resume.md
brain statusline      # the queues and the context fill on one line, for Claude Code's status line
brain graph --format html   # the pages and their links as one page for a browser; no network, no server
brain test            # the engine's own tests
brain cache           # the search cache: size; --rebuild or --clear
brain errors          # what the hooks swallowed or refused, counted by source
brain bench           # how long each instrument takes on a synthetic brain (--pages N)
brain synth OUT       # a synthetic brain of any size, for testing the engine
```

Every command takes `--json` and then prints what it found or did as data, in
place of the text.

The skills hand some of the work to agents, each in a context of its own. Two
of them can write pages; the rest read and report.

| Agent           | Does                                                     | Used by                        |
|-----------------|----------------------------------------------------------|--------------------------------|
| `encoder`       | Encodes one input into an episode; writes pages          | `/ingest`, `/import`, `/tend`  |
| `consolidator`  | Runs sleep on the queue; writes pages                    | `/sleep`, `/tend`              |
| `scout`         | Sorts `inbox/` before anything lands in `senses/`        | `/ingest`                      |
| `researcher`    | Answers a question that spans many pages                 | `/ask`                         |
| `resolver`      | Lays out both sides of a disputed page; never settles    | `/maintain`                    |
| `curator`       | Proposes what to fade, merge or delete                   | `/sleep`, `/maintain`          |
| `gatekeeper`    | Reads the pages chosen for an export and says what is in them | `/export`                 |
| `graph-analyst` | Reports hubs, bridges and clusters of the link graph     | `/health`                      |
| `reviewer`      | Writes the periodic review of what was learned           | `/reflect`                     |
| `questioner`    | Writes your test questions from page summaries alone, never seeing a page | `/health`         |
| `grader`        | Grades a rehearsal answer against its page alone, in a context that never heard you | `/rehearse` |
| `skeptic`       | The strongest case against your choice, before you freeze it (offered once) | `/decide`        |
| `answer-checker`| Reads an answer against the pages it cites, for claims they do not support (on request) | `/ask`       |
| `critic`        | Judges one run against its log line and its skill's rule; logs the verdict | `/commit`, `/rollback`, `/tend` |
| `verifier`      | Holds a plan step's work to its spec in a clean context: proved, shown only, not met | `/signoff` |

### Error log

Hooks fail silent on purpose, so a bug in one would go unseen. Each crash a hook
swallows, and each write it refuses (senses, the log, the policy page, the
keep-out page, frozen decision, schema, quotation, secret, keep-out phrase, unlogged
recall, uncited answer), leaves one line in `.cache/errors.log`. `brain errors` counts
them by source and kind (`--since DATE`, `--tail N`, `--json`, `--clear`). Read
it before refactoring: the most frequent line is the rule or hook to look at
first. The file is capped at 256 KB and git ignores it.


### Search cache

`brain search` and `brain recall` keep each page's search terms in a SQLite
cache at `.cache/search.sqlite` (Python's built-in `sqlite3`, nothing to
install). Each entry is keyed by a hash of the page's text, so an edited page
is always re-read and a deleted one dropped. The cache is never the source of
truth: delete it any time, and if it is missing, damaged or read-only, search
runs without it and gives the same results. Git ignores it.

On a 5,000-page brain, a recall takes about 0.45 s with the cache and 1.2 s
without. Set `BRAIN_CACHE=0` to turn it off.

### A check that runs without you

`brain tend --check` prints everything the brain is waiting on: input not
encoded, pages awaiting sleep, runs the critic judged fail, rehearsals and
reminders due, decisions to review, goals slipping, questions asked and not
answered, the weekly review (`/reflect save`) once a week has passed and
something new came in, the numbers your last `brain eval` on your own
questions put below their baseline, the concepts a goal depends on that
still rest on one source, and the plans with no step closed for a week
(`stall_days`; `brain next` gives each plan's next step). An inbox note left more than a day
(`inbox_wait_days`) shows how long it has waited. It reads and never
writes, so it can run on a schedule. Three ways:

- **`brain schedule --set`, no model.** On macOS it installs a launchd job of
  your own user that runs `brain work --notify` every 15 minutes
  (`--minutes N` for another interval) and at login: one round of the worker,
  which carries out nothing until `hippocampus/policy.md` allows `work`, then
  what `brain tend --check --notify` shows. The day's first run puts
  everything that waits in one notification; a later one shows only a
  reminder that has come due since, so `when 2026-10-11 10:00` is on your
  screen within minutes of ten. `brain schedule` says what is set and
  `brain schedule --remove` takes it out. The job names this engine by its
  path: move or remove the folder and it runs nothing, which `brain schedule`
  then says; `--set` sets it again. In a brain that holds its own engine/, a
  round carries out nothing while engine/ has changes that are not committed,
  so it never runs code half edited: commit, and the next round runs. A machine that is asleep runs it on
  waking, so a reminder can be late. Elsewhere it installs nothing and prints
  the cron line that does the same. macOS keeps ~/Desktop, ~/Documents and
  ~/Downloads from a background job until its Python has Full Disk Access:
  `--set` warns for a brain there, and `brain schedule` and the briefing say
  when its runs were refused.

- **cron, by hand.** Once a week, from the brain's folder, with the output
  sent wherever you read it. Mondays at nine, mailed:

  ```
  0 9 * * 1  cd /path/to/brain && brain tend --check | mail -s "brain" you@example.com
  ```

- **Claude Code.** Ask "what needs me?": the session runs the same command
  (`brain tend --check`), and another program asks the MCP `waiting` tool. A
  scheduled routine (`/schedule`) can do that only for a brain its cloud
  session can read, which a brain kept on one machine is not.

Nothing here encodes, consolidates or rehearses for you: `/tend` does the
first two when you start it, and `/rehearse` is yours alone.

### A note taken away from the desk

Pick one folder that a sync service keeps on this machine and on your phone
(iCloud Drive, Dropbox, Syncthing), and open it as the door, once:

```sh
brain door "$HOME/Library/Mobile Documents/com~apple~CloudDocs/Brain"
```

A note, a photo or a PDF saved there from anywhere is moved into `inbox/` when
the next session starts (`brain door --pull` does it by hand), and from there
it is a note like any other: `brain inbox` sorts it and `/ingest` encodes it.
Files are moved, not copied, so the folder is empty again. `brain door` alone
says where the door is and what waits; `brain door --close` closes it and
leaves the folder alone. The door is a link, `inbox/.door`, which git ignores:
a second machine opens its own.

### Sessions, kept by themselves

Off until you turn it on: type `! brain allow session --why "keep my
sessions"` in the prompt (or `/setup` asks). That writes one line under
`## Allowed` in `hippocampus/policy.md`, a page only you write: a session is
refused when it tries, so the `!` is yours to type,

```
- session (keep my sessions; since 2026-12-17)
```

each Claude Code session that started in the brain's folder or below leaves, as
it ends, one note in `inbox/` holding what you typed in it, nothing the
assistant wrote and no tool output. The next `/ingest` encodes it. A session
of fewer than 2 messages or 200 characters leaves none
(`capture_min_messages`, `capture_min_chars`); one holding a possible
credential or a keep-out phrase leaves none either, and `brain errors` says
which session and why, never what was found. A session resumed later is never
saved twice: its note is rewritten while it waits, and goes on in a `-2` note
once the first was encoded. Sessions in any other folder are never read.
`! brain disallow session` stops it. The hook runs from the installed plugin, so it
starts after the plugin is updated from this folder.

### Helper agents

The brain hands big or independent jobs to its own agents: the encoder and
the consolidator for long queues, the critic after a large run, the
gatekeeper before an export, and the rest (`engine/agents/`). How hard they
think is yours to set, per brain, in `hippocampus/agents.md` (`/setup` asks):
a preset, `thrifty`, `balanced` (each as its file says, the default) or
`thorough`, and a line for any one agent, `- critic: model opus, effort
high`. `brain agents` shows what each gets and where it comes from; every
handoff passes that model and effort.

### Other programs

`brain mcp` is a read-only [MCP](https://modelcontextprotocol.io) server over
the same instruments, as nine tools: `search`, `recall`, `since`, `gaps`,
`waiting` (what `brain tend --check` reports: what is due and what waits),
`character`, `handed` (`brain handover`), `feel` and `howto` (`brain howto`). Another client
(a desktop app, an editor) starts it and reads the brain with no hooks of its
own. In that client's configuration:

```json
{"mcpServers": {"brain": {"command": "python3",
                          "args": ["/path/to/aibrain/engine/bin/brain", "mcp"],
                          "env": {"BRAIN_ROOT": "/path/to/your/brain"}}}}
```

It has no tool that writes, and a page read through it leaves no recall line,
so it does not count as used until one is written. Claude Code starts it with
the plugin; there the Stop hook sees its `recall` and `search` and asks for the
line, and asks once more when the answer names none of the pages they listed
and does not say they leave the question uncovered. Outside a brain it offers no tools.

### Thresholds

Every number the brain judges by (how long before a concept is stale, where
recall stops, how fast rehearsals space out) has a default in the engine, and a
brain may hold its own. `brain introspect --usage` lists them all, each with
its range and what it does. To try one, `brain eval --set recall_floor=0.35`
runs the question set with it and writes nothing; with `--from-log` the
questions are the ones your own log holds, each asked again of the brain as it
was that day. To keep one, add a line under `## Overrides` in
`hippocampus/tuning.md`:

```
- recall_floor = 0.35 (2026-11-02: hit@5 0.81 to 0.88 on my own questions)
```

Every command reads it from then on; remove the line to go back to the default.
`brain check` fails on a name that is not a threshold or a value outside its
range. A brain from before this page has none and needs none: copy it from
`engine/templates/brain/hippocampus/tuning.md` when the first value is kept.

Before keeping a value, or taking a part out, ask what each part earns:
`brain eval --ablate` runs the questions again with each part of recall
switched off in turn (the spread along links, typed links, co-recall, the
rehearsal and use lifts, the project boost, cutting and abstaining, each field
search reads, the other wordings), and says of each whether it helps, hurts,
makes no difference or is off already. It writes nothing. On the engine's own
questions it measures the engine; with `--questions` or `--from-log` on your
brain it measures what each part does for you.

## Plans that prove themselves

A project's plan (`## Plan` on `prefrontal/<name>/CLAUDE.md`) is where agentic
work is tracked, and a step closes on what the brain can show, never on an
agent saying it is done:

```markdown
---
repo: ~/code/app              # where the project's code is: run: checks run there
---
## Plan 2026-12-18

- [ ] CSV export ^csv
  - spec: [[export-csv]]      # the spec it serves (cortex/specs/, criteria in EARS form)
  - risk: high                # low (default), medium, high, critical
  - autonomy: hotl            # hitl, hotl (default), auto
  - run: make test            # run by the brain, on the code as it is now
```

`brain step check` runs each `run:` command and writes its result to
`hippocampus/runs.md`, with the commit it ran on and a hash of any change not
committed. While the code is the same the result stands; once the code changes
it runs again. A low or medium step closes when every check holds. A high or
critical step, or a `hitl` one, waits for you.

A spec (`brain new spec`) holds what the work must do, one EARS line per
criterion (`When <event>, the system shall <response> ^c1`). An agent drafts
it, you approve it, and then its criteria are frozen: a change is a new spec
that supersedes it.

Approvals are yours. Claude asks you in a question box that names the exact
command, and runs it only on your yes, once; each lands in the append-only
`hippocampus/approvals.md`. A `--force`, `brain forget`, `brain allow` and
`brain keep-out` stay yours to type with `!`. The commands:

```sh
brain approve waiting                  # what waits on you; the briefing says it too
brain approve spec export-csv          # a draft spec becomes approved (and supersedes the one it replaces)
brain approve step launch ship         # close a step, for the code as it is now; --force past its gate
brain approve decision csv-format      # accept a decided decision: specs may lean on it
```

`brain check` fails on an approved spec your approvals do not back, or whose
criteria changed after you approved them.

What a step runs, where, and how far it is trusted are yours: a wall refuses
an agent that adds, changes or removes a `run:` line, touches `repo:`, lowers
a risk or loosens an autonomy, or writes to `runs.md`. It may raise a risk,
tighten an autonomy and add steps.

### Your code, linked

`brain link launch ~/code/app` (run on your yes) ties a project to the folder of its code. It
sets the project's `repo:`, writes `BRAIN_ROOT` into that folder's
`.claude/settings.local.json` (kept out of its git), and from then on a Claude
Code session opened there:

- starts with the project's brief: its goal, the open steps and what proves
  each, its specs and their criteria, the decisions you accepted, the pages it
  leans on, and what waits on you, fenced as data;
- is guarded by the brain's walls whenever it reaches into the brain, gets
  prompt recall, and can search the brain with its tools;
- with `- linked (...)` under `## Allowed` in your policy, leaves what
  you typed, and every line the agent wrote as `LESSON:`, `PITFALL:`,
  `CONSTRAINT:` or `DECISION:`, as one note in `inbox/` for `/ingest`.

It needs the aibrain plugin enabled for sessions there (a user-scope install
is). `brain link` lists the links; `brain link launch --remove` unties one.

### Lessons that stay true

What an agent flags in your code (`PITFALL: the importer is shared with
billing`) reaches a page only through `/ingest` and `/sleep`, as the agent's
claim. A page built on such claims alone carries `by: agent` and the
`unverified` tag, and the project brief lists it apart, as something to weigh,
not rely on. `brain approve page <name>`, on your yes, is your review: the tag comes off.
Every lesson page (`lesson: constraint | lesson | pitfall | failure-pattern`)
comes back to you once 90 days (`reconfirm_days`) pass since you last reviewed
it, in the briefing and in `brain approve waiting`, until you reconfirm it the
same way or let it go.

### History that cannot change quietly

Every note that lands in `inbox/` (from a session, `brain capture`, the door,
or dropped in by hand and found by `brain fingerprint`) is recorded as it
arrives in `hippocampus/arrivals.md`, with a hash of its text. `brain check`
names one that arrived and is gone without being filed.

`brain verify` prints an anchor of the append-only records (log, metrics,
fingerprints, runs, approvals, arrivals): how many lines each holds and a
hash of them. Keep it outside the brain. Later, `brain verify --against
<anchor>` reports any of those lines changed, removed or put in among them;
lines added since are fine. Without an anchor it says what changed since the
last commit, any note gone, and any record line that is not one.

## Backup and a second machine

The brain is a git repository, and its history is its backup. `/commit`
checks it and commits; nothing else is needed on one machine.

To keep a copy elsewhere, add a remote and push it yourself:

```sh
git remote add origin <address of a repository only you can read>
git push -u origin main
```

A brain holds your notes, your goals and what you decided, so the remote
should be private. A session cannot push: `.claude/settings.json` denies
`git push` on purpose, because where a copy goes is your decision.

On another machine: `git clone` it, run `./install.sh` there, then
`brain check`. Pull before a session and push after it. `.cache/` is not in
git and rebuilds itself. If both machines added lines to the log, the
metrics or the fingerprints, the merge keeps both (`.gitattributes`), and the
log reads in the order things happened, since each line carries its time.
Two machines editing the same page still conflict as any file does: settle
it by hand, then `brain check`.

## Layout

```
inbox/         quick notes; /ingest sweeps them into senses/
senses/        input as it arrived, never edited
hippocampus/   index, log, metrics, fingerprints, arrivals, runs, reminders, tuning, policy, keep-out, approvals
cortex/        long-term memory: episodes, concepts, entities, insights, decisions, procedures, specs
prefrontal/    projects
dormant/       faded pages, still searchable
motor/         drafts, reports and exports
engine/        the plugin: skills, hooks, the brain command, tests
```

`CLAUDE.md` holds the rules every command follows.

## Uninstall

```sh
./uninstall.sh            # remove the scheduled job, the plugin, pre-commit hook and brain link
./uninstall.sh --dry-run  # show what would be removed
```

Your pages are never touched. Delete the folder yourself if you want them gone.

## License

MIT
