"""The brain looking at itself: health metrics and the queues sleep works from.

Usage:
    brain introspect [--json] [--queue] [--due] [--decisions] [--open] [--goals] [--projects]
                                  [--dormant] [--stale] [--snapshot] [--remind] [--links]
                                  [--hubs] [--bridges] [--clusters] [--tags] [--graph] [--usage]
                                  [--gaps] [--salience] [--sources] [--people] [--context]

Default output is the four health metrics (orphan rate, average degree,
components, stale-concept rate) with a verdict on each, plus counts and the
most recalled pages. Only what is asked for is computed: that summary, and
each flag's own views. `--json` with no flag gives the whole report, apart
from the graph views and the link suggestions, which cost more; with flags it
gives the summary and those flags' views. `links` is always the number of
links; `--links` adds `link_suggestions`. `tuning` is the thresholds this
brain overrides (hippocampus/tuning.md), {} for most: the numbers named below
are the defaults, and the text prints the brain's own.
  --queue    episodes and reviewed decisions awaiting consolidation, and
             candidate ideas by how many distinct sources name them (two or
             more is the bar for a concept page; episodes sharing a url or an
             input are one source; /explore episodes are listed apart and
             never count toward it; `salient` marks one from a salience 4+
             episode), and new episodes that contradict a page (prediction
             error); and how encoding is doing: links an episode makes on
             average, and how many held ideas two sources or more name
  --due      concept and insight pages due for rehearsal on the spaced-retrieval
             schedule: pages the owner's goals depend on first, then the ones
             the owner keeps missing, then the more salient, then those most
             often missed (shown from 3 rehearsals); and, due or not, the pages
             missed in at least half of 3 or more rehearsals
  --decisions  decisions due for an outcome review, open decisions, how
             reviewed ones turned out against what was expected, and for each
             decision in force: its `revisit_if` line, its claims by tag (a
             decision resting mostly on guesses is marked), and across reviews
             how many assumptions and hypotheses held; the Brier score of the
             owner's stated probabilities, and the reference class by tag
  --goals    the owner's goals (OWNER.md > Goals): state (open,
             past-due, stale, done, dropped), days left, the pages behind
             each, goals with nothing behind them, and goals at risk (due
             within 30 days with nothing edited or recalled in 28)
  --remind   intentions (hippocampus/intentions.md) whose date has come, and
             those waiting on an event; the ones the brain carries out
             itself (a line ending do `action`, or several for a plan),
             each with where it stands (scheduled, ready, started, passed,
             finished, failed, waiting), how many parts of a plan have
             passed, and the steps the log holds of it; and the ones
             handed to another program (a line ending for `program`), each
             scheduled, handed, or returned with the episode that reports
             on it
  --links    pairs of pages not linked that probably should be: shared
             neighbours (Adamic-Adar) and pages recalled together
  --projects each project in prefrontal/: status, goal, the pages it uses,
             the decisions that name it and what is in its feedback/
  --snapshot append today's metrics to hippocampus/metrics.md as one line of
             data and print the change since the previous snapshot; the only
             flag that writes, and at most once a day
  --open     what is unresolved: pages tagged disputed or to-revisit, and
             every (contradicts:: [[...]]) link
  --dormant  pages sleep would propose moving to dormant/: unlinked, never
             recalled and untouched for 180 days, unless salient or hand-written
  --stale    concept pages untouched for 90+ days, oldest first
  --hubs     pages with outsized inbound degree: candidates for a split
  --bridges  pages holding clusters together: highest betweenness, and
             cut points whose removal disconnects the graph
  --clusters what the brain is actually about, by label propagation, and
             clusters of 4+ concepts no insight frames yet (schema candidates)
  --tags     every tag in use with its count
  --graph    all four graph views (betweenness is O(pages x links), so above
             500 pages it is estimated from 200 starting pages, and says so)
  --usage    what is actually used: log operations by count and by month,
             the operations, typed-link relations and tags never used, and
             progress to the calibration checkpoint (20 inputs, 4 sleeps):
             the evidence for deciding which features stay; and every
             threshold with its range, what it does and this brain's value
             (its default too, where the brain overrides it, and the trait
             that moved it when one did), for that review; and every trait
             with its value here and the thresholds it moves
  --gaps     what was asked and not answered: the recall lines that named no
             page, most asked first. Questions that share a rare word (one
             under 5% of the pages hold) are one gap, known by the words they
             all share; a later question that did name pages and holds those
             words closes it. With each: the ideas held on an episode and the
             pages listed under the index's Gaps that it names, which is where
             to start reading. From the log only
  --salience how the mark of what matters is spread: episodes by the level
             they carry, and of the pages built on them how many carry a mark
             and how many take one from an episode (up to 3: it moves the
             order of rehearsal and the time to fade). Then the episodes
             marked 1 to 3 for no reason the pages show: they link no page a
             live goal or project depends on and say the opposite of none, so
             high stakes is the reason left, or a goal since closed. And the
             pages that carry 4 or more, which never fade, that no live goal
             reaches and nothing has used for 180 days: ask the owner whether
             each still matters; only their answer changes a mark
  --sources  how each source's claims fared. A source is an author, or a site
             (episodes by one author, or on one site, are one source, and an
             episode that relays a piece of work is counted with what it
             reports); a claim is a page built on one of its episodes. For
             each: its episodes, its claims, how many of them a second
             independent source also makes, how many rest on it alone, and
             the ones another record says the opposite of. It counts claims only: what a source got
             right says nothing of what it meant, and one or two episodes say
             little of a source
  --people   what the pages hold of each person, a page of `kind: person`:
             four readings, each with what it rests on. Known: the
             episodes that name them, are theirs (`author` is the page's
             title or an alias) or relay their work, and the day of the
             last. Said: how the claims of their episodes fared, counted as
             --sources counts a source's, so two authors on one site are
             no second source for each other. Reminders: the ones that name
             them, and how each ended. Against: what one of their episodes
             says the opposite of, a decision being the owner's own
             choice. None is stored and they are never added up: how a
             claim fared says nothing of what was meant, and no reading is
             a verdict on the person
  --context  the context budget: the size of what loads every session (the
             root CLAUDE.md, the description of each skill and agent the
             model can see, the wake-up briefing) and of what loads on use
             (each skill and agent body), in bytes, lines and estimated
             tokens (bytes over 2.7, the ratio Claude Code's `/context`
             showed for this kind of text on 2026-10-07: an estimate, not
             a measurement); growth since the last snapshot; a
             warning when CLAUDE.md passes 200 lines. What the harness loads
             before the brain (other plugins, connectors) is not visible
             here: `/context` in Claude Code shows it
"""
import glob
import json
import os
import re
import subprocess
import sys
from collections import Counter

from vaultlib import (CHARACTER_FILE, TUNING_PATH, Tuning, Vault, plan_said, shown, stamp, system_path,
                      verdicts)

TOP = 10
GAP_QUESTIONS = 3  # wordings of one gap printed; --json has them all
COURSE_STEPS = 4   # steps of one reminder's course printed; --json has them all
METRICS = system_path("metrics")
SNAPSHOT_LINE = re.compile(r"^(\d{4}-\d{2}-\d{2}) (\{.*\})$")
SNAPSHOT_KEYS = ("pages", "links", "avg_degree", "orphan_rate", "components", "main_component_share",
                 "stale_concept_rate", "awaiting_consolidation", "due_for_rehearsal", "decisions_due",
                 "session_bytes")
ENGINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# A view's entry in the text above: `  --flag`, what it shows, and the indented lines that go on with it.
FLAG_TEXT = re.compile(r"^  --(\w+) +(.*(?:\n {4,}\S.*)*)", re.M)
ROOT_FILE_LINES = 200  # past this the root CLAUDE.md is followed less well (Anthropic's guidance, as the source cites it)
# What `/context` reported on 2026-10-07 against the bytes on disk: the root file 6,854 bytes as 2,600
# tokens, the skill listing 4,189 as about 1,440, the agent listing 1,167 as 465. Markdown with paths and
# backticks runs denser than plain prose (about 4). Recheck against `/context` when the model changes.
BYTES_PER_TOKEN = 2.7


def snapshots(root):
    """[(date, metrics)] already recorded in metrics.md, oldest first."""
    path = os.path.join(root, METRICS)
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for m in filter(None, (SNAPSHOT_LINE.match(line.strip()) for line in fh)):
            try:
                out.append((m.group(1), json.loads(m.group(2))))
            except ValueError:
                continue  # a damaged line is not a snapshot; it must not stop the next one
    return out


def snapshot(root, r, today):
    """Append today's metrics (once a day) and return (previous, current, changes)."""
    history = snapshots(root)
    current = {k: r[k] for k in SNAPSHOT_KEYS if k in r}
    previous = history[-1] if history else None
    if not (previous and previous[0] == today):
        path = os.path.join(root, METRICS)
        with open(path, "a+", encoding="utf-8", errors="replace") as fh:
            fh.seek(0)
            existing = fh.read()
            # Start on a fresh line, or the snapshot is glued to the last one and never read back.
            lead = "" if not existing or existing.endswith("\n") else "\n"
            fh.write(f"{lead}{today} {json.dumps(current, sort_keys=True)}\n")
    else:
        previous = history[-2] if len(history) > 1 else None
    changes = {k: round(current[k] - previous[1][k], 2) for k in current
               if previous and k in previous[1] and current[k] != previous[1][k]}
    return previous, current, changes


def tokens_estimate(text):
    """Estimated tokens: the text's bytes over BYTES_PER_TOKEN."""
    return round(len(text.encode("utf-8")) / BYTES_PER_TOKEN)


def measure(what, text):
    return {"what": what, "bytes": len(text.encode("utf-8")), "lines": len(text.splitlines()),
            "tokens_est": tokens_estimate(text)}


def definition(path):
    """(fields, body) of a skill or agent file; a folded `description: >-` is read as one line."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    head, _, body = text[4:].partition("\n---\n") if text.startswith("---\n") else ("", "", text)
    fields, key = {}, None
    for line in head.splitlines():
        m = re.match(r"([\w-]+):\s*(.*)$", line)
        if m:
            key, value = m.group(1), m.group(2).strip()
            fields[key] = "" if value in (">", ">-", "|", "|-") else value
        elif key and line.startswith(" "):
            fields[key] = (fields[key] + " " + line.strip()).strip()
    return fields, body


def wake_up_output(root):
    """What the SessionStart hook prints for this brain today.

    It only reads: run with `--look`, the hook counts what waits at the door (`brain door`) and
    brings nothing in, which a session's own briefing does.
    """
    try:
        r = subprocess.run([sys.executable, os.path.join(ENGINE, "hooks", "wake_up.py"), "--look"], capture_output=True,
                           text=True, timeout=30, cwd=root, env=dict(os.environ, CLAUDE_PROJECT_DIR=root))
        return r.stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def context_budget(root):
    """What the brain puts in the context: every session, and when a skill or agent is used."""
    path = os.path.join(root, "CLAUDE.md")
    root_file = ""
    if os.path.exists(path):
        with open(path, encoding="utf-8", errors="replace") as fh:
            root_file = fh.read()
    listed, on_use, hidden = {"skill": [], "agent": []}, [], []
    for kind, pattern in (("skill", os.path.join("skills", "*", "SKILL.md")), ("agent", os.path.join("agents", "*.md"))):
        for path in sorted(glob.glob(os.path.join(ENGINE, pattern))):
            fields, body = definition(path)
            fallback = os.path.dirname(path) if kind == "skill" else os.path.splitext(path)[0]
            label = fields.get("name") or os.path.basename(fallback)
            on_use.append(measure(f"{kind} {label}", body))
            if fields.get("disable-model-invocation") == "true":
                hidden.append(label)
            else:
                listed[kind].append(f"{label}: {fields.get('description', '')}")
    every = [measure("CLAUDE.md", root_file),
             measure(f"skill descriptions ({len(listed['skill'])} listed, {len(hidden)} hidden)",
                     "\n".join(listed["skill"])),
             measure(f"agent descriptions ({len(listed['agent'])})", "\n".join(listed["agent"])),
             measure("wake-up briefing", wake_up_output(root))]
    warnings = []
    if every[0]["lines"] > ROOT_FILE_LINES:
        warnings.append(f"CLAUDE.md is {every[0]['lines']} lines, past {ROOT_FILE_LINES}: move detail to where it is used")
    return {"every_session": every, "session_bytes": sum(x["bytes"] for x in every),
            "session_tokens_est": sum(x["tokens_est"] for x in every),
            "on_use": sorted(on_use, key=lambda x: (-x["bytes"], x["what"])), "hidden_skills": hidden,
            "warnings": warnings}


def context_since(root, budget, today):
    """Growth against the last snapshot that recorded session_bytes, not counting today's."""
    for date, metrics in reversed(snapshots(root)):
        if date != today and "session_bytes" in metrics:
            return {"date": date, "session_bytes": metrics["session_bytes"],
                    "change": budget["session_bytes"] - metrics["session_bytes"]}
    return None


def pct(part, whole):
    return round(100 * part / whole, 1) if whole else 0.0


def _risk(r):
    return {p.rel: {"miss_rate": round(risk, 2), "attempts": n}
            for p in r["_due"] for risk, n in [r.vault.miss_risk(p)] if n >= r.vault.tuning.risk_min_attempts}


def _encoding(r):
    """How encoding is doing: what an episode links on average, and how many held ideas a second source has named."""
    vault = r.vault
    episodes = [p for p in vault.of_type("episode") if not p.generated]
    links = sum(not q.is_system for p in episodes for q in vault.links_from(p))
    held = [c for c in r["candidates"] if not c["page"] and c["episodes"]]
    return {"episodes": len(episodes), "links_per_episode": round(links / len(episodes), 1) if episodes else 0.0,
            "held": len(held), "held_by_two_sources": sum(c["sources"] >= 2 for c in held)}


def _decisions(r):
    vault = r.vault
    return {"due": [{"page": p.rel, "review": p.fields["review"]} for p in r["_decisions_due"]],
            "open": [p.rel for p in vault.of_type("decision") if p.fields.get("status") == "open"],
            "in_force": vault.decision_report(),
            "claim_results": vault.claim_results(),
            "brier": vault.brier(),
            "reference_class": vault.reference_class()}


def _bridges(r):
    between = r.vault.betweenness()
    return [{"page": p.rel, "betweenness": round(b, 3)}
            for p, b in sorted(between.items(), key=lambda kv: -kv[1])[:TOP] if b > 0]


def _hubs(r):
    inbound = r.vault.inbound()
    return [{"page": p.rel, "inbound": inbound[p]} for p in r.vault.hubs()]


# Every view of the report, by name. A view is computed when it is first asked for and kept
# (Report), and may ask for others. A name that starts with `_` is a part several views
# share: computed once, never printed.
def _intentions(r):
    """Reminders: due, waiting on an event, repeating, and how the ones that are over ended."""
    v = r.vault
    return {"due": [{"text": i["text"], "when": i["when"], "since": stamp(i["since"], i["timed"])} for i in v.due_intentions()],
            "waiting": [{"text": i["text"], "when": i["when"]} for i in v.waiting_intentions()],
            "repeating": [{"text": i["text"], "when": i["when"], "next": stamp(i["next"], i["timed"])}
                          for i in v.repeating_intentions()],
            "carried": [{"text": i["text"], "when": i["when"], "do": i["do"], "until": i["until"],
                         "plan": plan_said(i["steps"]), "part": i["stands"]["part"], "parts": len(i["steps"]),
                         "state": i["stands"]["state"], "attempts": i["stands"]["attempts"],
                         "course": [{"date": day.isoformat(), "time": time, "step": step, "attempt": attempt, "note": note}
                                    for day, time, step, attempt, note in i["stands"]["course"]]}
                        for i in v.carried_out()],
            "handed": [{"name": h["name"], "text": h["text"], "when": h["when"], "for": h["hand"], "until": h["hand_until"],
                        "state": h["state"], "episode": h["episode"]} for h in v.handed_over()],
            "closed": v.reminder_record()}


VIEWS = {
    "_components": lambda r: r.vault.components(),
    "_stale": lambda r: r.vault.stale_concepts(),  # (every concept, the stale ones)
    "_queue": lambda r: r.vault.unconsolidated(),
    "_due": lambda r: r.vault.due_for_rehearsal(),
    "_decisions_due": lambda r: r.vault.decisions_due(),
    "pages": lambda r: len(r.vault.knowledge),
    "by_type": lambda r: dict(Counter(p.type for p in r.vault.knowledge).most_common()),
    "links": lambda r: len(r.vault.knowledge_edges()),
    "avg_degree": lambda r: round(2 * r["links"] / r["pages"], 2) if r["pages"] else 0,
    "orphan_rate": lambda r: pct(len(r.vault.orphans()), len(r.vault.linked_to())),  # records are never orphans
    "components": lambda r: len(r["_components"]),
    "main_component_share": lambda r: pct(len(r["_components"][0]), r["pages"]) if r["_components"] else 0.0,
    "verdicts": lambda r: verdicts(r["orphan_rate"], r["avg_degree"], r["main_component_share"], r["pages"],
                                   r.vault.tuning),
    "tuning": lambda r: r.vault.tuning.changed(),
    "stale_concept_rate": lambda r: pct(len(r["_stale"][1]), len(r["_stale"][0])),
    "broken_links": lambda r: len(r.vault.broken),
    "awaiting_consolidation": lambda r: len(r["_queue"]),
    "due_for_rehearsal": lambda r: len(r["_due"]),
    "decisions_due": lambda r: len(r["_decisions_due"]),
    "goals": lambda r: r.vault.goal_report(),
    "projects": lambda r: r.vault.project_report(),
    "relations": lambda r: dict(sorted(Counter(rel for _, rel, _ in r.vault.typed_edges()).items())),
    "calibration": lambda r: r.vault.calibration(),
    "usage": lambda r: r.vault.usage(),
    "most_recalled": lambda r: [{"page": p.rel, "recalls": n} for p, n in
                                sorted(r.vault.recall_count.items(), key=lambda kv: -kv[1])[:10]],
    "stale": lambda r: [{"page": p.rel, "updated": p.updated.isoformat()} for p in r["_stale"][1]],
    "queue": lambda r: [p.rel for p in r["_queue"]],
    "candidates": lambda r: [{"name": c["name"], "episodes": len(c["episodes"]), "sources": c["sources"],
                              "generated": len(c["generated"]), "salient": c["salient"],
                              "page": c["page"].rel if c["page"] else None} for c in r.vault.candidate_tally()],
    "candidate_pairs": lambda r: [{"a": x["a"], "b": x["b"], "page": x["page"].rel if x["page"] else None,
                                   "why": x["why"], "words": x["words"]} for x in r.vault.candidate_pairs()],
    "contradictions": lambda r: [{"episode": a.rel, "page": b.rel, "status": b.fields.get("status")}
                                 for a, b in r.vault.contradiction_queue()],
    "encoding": _encoding,
    "due": lambda r: [p.rel for p in r["_due"]],
    "risk": _risk,
    "missed_often": lambda r: [{"page": p.rel, "misses": m, "attempts": n} for p, m, n in r.vault.missed_often()],
    "decisions": _decisions,
    "intentions": _intentions,
    "dormant": lambda r: [p.rel for p in r.vault.dormant_candidates()],
    "open": lambda r: {k: [p.rel if not isinstance(p, tuple) else f"{p[0].rel} contradicts {p[1].rel}" for p in v]
                       for k, v in r.vault.open_items().items()},
    "gaps": lambda r: r.vault.unanswered(),
    "salience": lambda r: r.vault.salience_report(),
    "sources": lambda r: r.vault.track_records(),
    "people": lambda r: r.vault.relationships(),
    # The graph views cost more (betweenness is pages x links), so they come only when asked for.
    "hubs": _hubs,
    "bridges": _bridges,
    "bridges_estimated": lambda r: r.vault.betweenness_estimated(),
    "cut_points": lambda r: [p.rel for p in r.vault.cut_points()],
    "clusters": lambda r: [{"size": len(c), "core": [p.title for p in c[:3]]} for c in r.vault.clusters()],
    "schema_candidates": lambda r: [[p.rel for p in c] for c in r.vault.schema_candidates()],
    "tags": lambda r: r.vault.tag_counts(),
    "link_suggestions": lambda r: [{"pages": [a.rel, b.rel], "score": s, "why": why}
                                   for a, b, s, why in r.vault.link_suggestions()],
}
# What the default output prints, and so what every run computes.
SUMMARY = ("pages", "by_type", "links", "avg_degree", "orphan_rate", "components", "main_component_share", "verdicts",
           "stale_concept_rate", "broken_links", "awaiting_consolidation", "due_for_rehearsal", "decisions_due",
           "goals", "projects", "calibration", "most_recalled", "tuning")
# What each flag adds to the summary. --goals and --projects print views the summary already holds.
FLAG_VIEWS = {
    "queue": ("queue", "candidates", "candidate_pairs", "contradictions", "encoding"),
    "due": ("due", "risk", "missed_often"),
    "decisions": ("decisions",),
    "open": ("open",),
    "goals": (),
    "projects": (),
    "dormant": ("dormant",),
    "stale": ("stale",),
    "remind": ("intentions",),
    "links": ("link_suggestions",),
    "hubs": ("hubs",),
    "bridges": ("bridges", "bridges_estimated", "cut_points"),
    "clusters": ("clusters", "schema_candidates"),
    "tags": ("tags",),
    "usage": ("usage",),
    "gaps": ("gaps",),
    "salience": ("salience",),
    "sources": ("sources",),
    "people": ("people",),
}
# `--json` with no flag: the whole report, apart from the graph views and the link suggestions.
EVERYTHING = ("pages", "by_type", "links", "avg_degree", "orphan_rate", "components", "main_component_share",
              "verdicts", "stale_concept_rate", "broken_links", "awaiting_consolidation", "due_for_rehearsal",
              "decisions_due", "goals", "projects", "relations", "calibration", "usage", "most_recalled", "stale",
              "queue", "candidates", "candidate_pairs", "contradictions", "encoding", "due", "risk", "missed_often", "decisions",
              "intentions", "dormant", "open", "gaps", "salience", "sources", "people", "tuning")
ORDER = EVERYTHING + ("hubs", "bridges", "bridges_estimated", "cut_points", "clusters", "schema_candidates", "tags",
                      "link_suggestions")
GRAPH = ("hubs", "bridges", "clusters", "tags")  # the flags `--graph` stands for


class Report:
    """The report, a view at a time: each view is computed when first asked for, and kept."""

    def __init__(self, vault):
        self.vault = vault
        self.kept = {}

    def __getitem__(self, name):
        if name not in self.kept:
            self.kept[name] = VIEWS[name](self)
        return self.kept[name]

    def only(self, names):
        """{name: view} for these views, in the report's own order."""
        return {name: self[name] for name in ORDER if name in names}


def report(vault, flags=(), everything=False):
    """The views a run needs: the summary and what each flag adds, or `everything` (`--json` with no flag)."""
    names = set(EVERYTHING) if everything else set(SUMMARY).union(*(FLAG_VIEWS[flag] for flag in flags))
    return Report(vault).only(names)


def brier_line(b, needed):
    """The calibration score with its count; no score until there are enough (`needed`) to mean anything."""
    if not b["n"]:
        return "probabilities: none scored yet (write guesses as [hypothesis 70%], review them held/failed)"
    if not b["enough"]:
        return f"probabilities: {b['n']} scored, too few to judge (needs {needed})"
    buckets = ", ".join(f"{k} said: {v['held']}/{v['n']} held" for k, v in b["buckets"].items())
    return f"probabilities: Brier {b['score']} over {b['n']} (0 perfect, 0.25 = always 50%); {buckets}"


def decision_line(d):
    """One decision in force: its page, what reopens it, and what its reasoning is made of."""
    mix = d["claims"]
    guesses, seen = mix.get("assumption", 0) + mix.get("hypothesis", 0), mix.get("observation", 0)
    return (f"{d['page']}{'  TO REVISIT' if d['triggered'] else ''}\n      revisit if: {d['revisit_if'] or '(none)'}"
            f"\n      claims: {', '.join(f'{t} {n}' for t, n in mix.items()) or 'none tagged'}"
            + ("  (rests mostly on guesses)" if guesses > seen else ""))


def gap_line(g):
    """One gap: how often it was asked, the words it is known by, its questions, and where to start reading."""
    shown = g["questions"][:GAP_QUESTIONS]
    more = len(g["questions"]) - len(shown)
    start = ([f"held on an episode: {', '.join(g['held'])}"] if g["held"] else []) + \
            ([f"a gap in the index: {', '.join(f'[[{name}]]' for name in g['index_gaps'])}"] if g["index_gaps"] else [])
    return (f"{g['asked']:>3}x  {', '.join(g['words'])}  (last {g['last']})"
            + "".join(f"\n        {q}" for q in shown)
            + (f"\n        and {more} more (--json has every wording)" if more else "")
            + (f"\n        start with: {'; '.join(start)}" if start else ""))


def carried_line(i):
    """One reminder with an action: what it does and when, where it stands, and the last steps said of it."""
    steps = i["course"][-COURSE_STEPS:]
    at = f"; {i['part']} of {i['parts']} parts passed" if i["parts"] > 1 and i["state"] != "finished" else ""
    return (f"{i['state']:<9} {i['text']}  (when {i['when']}: do {i['plan']}{at})"
            + "".join(f"\n        {' '.join(filter(None, (s['date'], s['time'], s['step'], s['attempt'])))}"
                      + (f": {s['note']}" if s["note"] else "") for s in steps))


def source_line(s):
    """One source: its claims, and how many a second source also makes, rest on it alone or are contradicted."""
    return (f"{s['episodes']:>4} episode{'s' * (s['episodes'] != 1)}  {s['source']}: {s['claims']} "
            f"claim{'s' * (s['claims'] != 1)}, {s['shared']} also made by a second independent source, "
            f"{len(s['alone'])} on it alone, {len(s['contradicted'])} contradicted"
            + (f" ({', '.join(s['contradicted'])})" if s["contradicted"] else "")
            + (f"; {s['relayed']} of the episodes only relay it" if s["relayed"] else ""))


def person_line(p):
    """One person: the four readings, a line each, with the reminders and the pages that are named under them."""
    k, s = p["known"], p["said"]
    n, by, claims = len(k["episodes"]), len(s["own"]), len(s["claims"])
    shared, doubted = sum(bool(c["with"]) for c in s["claims"]), [c["page"] for c in s["claims"] if c["against"]]
    state = Counter(i["state"] for i in p["reminders"])
    late = [i["late"] for i in p["reminders"] if i["late"]]
    out = [f"{p['name']}  ({p['person']})",
           f"    known      {n} episode{'s' * (n != 1)}, {k['own']} of them theirs"
           + (f"; the last on {k['last']}, {k['days']} days ago" if k["last"] else ""),
           f"    said       {by} episode{'s' * (by != 1)} of their own: {claims} claim{'s' * (claims != 1)}, "
           f"{shared} also made by a second independent source, {claims - shared} by no second one, "
           f"{len(doubted)} contradicted" + (f" ({', '.join(doubted)})" if doubted else "")
           + (f"; {len(s['relayed'])} more only relay them" if s["relayed"] else ""),
           f"    reminders  {state['done']} done" + (f" ({len(late)} after its day)" if late else "")
           + f", {state['dropped']} dropped, {state['due']} due, {state['open']} not yet due"]
    out += [f"               due since {i['day']}: {i['text']}" for i in p["reminders"] if i["state"] == "due"]
    out.append(f"    against    {len(p['against'])} of their episodes say the opposite of a page")
    out += [f"               {a['episode']} says the opposite of {a['page']}"
            + (", a choice of the owner's" if a["choice"] else "") for a in p["against"]]
    return "\n  ".join(out)


def listed(title, rows):
    return [f"\n{title}: {len(rows)}"] + [f"  {row}" for row in rows]


def flag_help():
    """{flag: what this module's own text says of it}, on one line: `brain introspect --help` prints it.

    A view is described once, at the top of this file, and that entry is its help.
    """
    return {flag: " ".join(text.split()) for flag, text in FLAG_TEXT.findall(__doc__)}


def arguments(ap):
    said = flag_help()
    for flag in (*FLAG_VIEWS, "graph", "snapshot", "context"):
        # argparse fills a help text in with `%`, so one written in it ("under 5% of the pages") is doubled.
        ap.add_argument(f"--{flag}", action="store_true", help=said[flag].replace("%", "%%"))


def asked(args):
    """The flags a run was given, `--graph` spelled out as the four views it stands for."""
    return [flag for flag in (*FLAG_VIEWS, "snapshot", "context")
            if getattr(args, flag) or (args.graph and flag in GRAPH)]


def run(root, args):
    vault = Vault(root)
    flags = [flag for flag in asked(args) if flag in FLAG_VIEWS]
    r = report(vault, flags, everything=args.json and not flags)
    if args.context or args.snapshot:
        budget = context_budget(root)
        budget["since"] = context_since(root, budget, vault.today.isoformat())
        r["session_bytes"] = budget["session_bytes"]
        if args.context:
            r["context"] = budget
    if args.snapshot:
        previous, current, changes = snapshot(root, r, vault.today.isoformat())
        r["snapshot"] = {"since": previous[0] if previous else None, "changes": changes}
    return r


def threshold_line(name, row):
    """One threshold as tuning.md takes it, then its default where the brain overrides it, its range and what it does."""
    was = f"default {shown(row['default'])}" + (f", moved by {row['by']}" if row["by"] else "") + "; " \
        if row["value"] != row["default"] else ""
    return f"{name} = {shown(row['value'])}  ({was}{row['low']} to {row['high']}): {row['what']}"


def summary_said(r, t):
    """What every run prints: the four metrics with a verdict on each, the queues, and the pages most recalled."""
    v = r["verdicts"]
    reviewed = sum(r["calibration"].values())
    out = [f"pages           {r['pages']}  " + " ".join(f"{kind}:{n}" for kind, n in r["by_type"].items()),
           f"links           {r['links']}   broken {r['broken_links']}",
           f"avg degree      {r['avg_degree']:.2f}   {v.get('avg_degree', '')}",
           f"orphan rate     {r['orphan_rate']}%   {v.get('orphan_rate', f'(healthy under {t.orphan_healthy})')}",
           f"components      {r['components']}   (main holds {r['main_component_share']}%) {v.get('components', '')}",
           f"stale concepts  {r['stale_concept_rate']}%   (untouched {t.stale_days}+ days)",
           f"to consolidate  {r['awaiting_consolidation']} pages   due to rehearse {r['due_for_rehearsal']}",
           f"decisions       {r['decisions_due']} due for review   {reviewed} reviewed"
           + (" (" + ", ".join(f"{k} {n}" for k, n in r["calibration"].items() if n) + ")" if reviewed else "")]
    if r["most_recalled"]:
        out += listed("most recalled", [f"{x['recalls']:>4}  {x['page']}" for x in r["most_recalled"]])
    return out


def queue_said(r, t):
    e = r["encoding"]
    return (listed("awaiting consolidation, oldest first", r["queue"])
            + listed("candidates (sources/episodes naming them; + generated by /explore, not evidence)",
                     [f"{c['sources']:>3}/{c['episodes']:<3} {c['name']}"
                      + ("  salient" if c["salient"] else "")
                      + (f"  +{c['generated']} generated" if c["generated"] else "")
                      + (f"  -> {c['page']}" if c["page"] else "") for c in r["candidates"]])
            + listed("possibly one idea twice (read both; a candidate that is the same idea counts as one, with both sources)",
                     [f"{x['a']} ~ {x['page'] or x['b']}  (shared: {', '.join(x['words'])})" for x in r["candidate_pairs"]])
            + listed("prediction errors (new episodes contradicting a page; sleep records both sides)",
                     [f"{x['episode']} contradicts {x['page']}" + (f" ({x['status']})" if x["status"] else "")
                      for x in r["contradictions"]])
            + [f"\nencoding: {e['episodes']} episodes, {e['links_per_episode']} links each; {e['held']} ideas held, "
               f"{e['held_by_two_sources']} of them named by two sources or more"])


def due_said(r, t):
    return listed("due for rehearsal (goals first, then the ones kept missing, salience, misses, most overdue)",
                  [p + (f"  misses {r['risk'][p]['miss_rate']:.0%} of {r['risk'][p]['attempts']}"
                        if p in r["risk"] else "") for p in r["due"]]) + (listed(
        f"kept missing, due or not (missed in {t.at_risk_share:.0%} or more of {t.risk_min_attempts}+ rehearsals)",
        [f"{x['page']}  missed {x['misses']} of {x['attempts']}" for x in r["missed_often"]])
        if r["missed_often"] else [])


def decisions_said(r, t):
    d = r["decisions"]
    out = listed("decisions due for an outcome review, most overdue first", [f"{x['review']}  {x['page']}" for x in d["due"]])
    out += listed("open decisions (not made yet)", d["open"])
    out += listed("decisions in force (revisit if ...; claims by tag)", [decision_line(x) for x in d["in_force"]])
    for tag, n in d["claim_results"].items():
        if sum(n.values()):
            out.append(f"{tag} lines in reviewed decisions: " + ", ".join(f"{k} {v}" for k, v in n.items()))
    out.append(brier_line(d["brier"], t.brier_min))
    out += listed("reference classes (reviewed decisions by tag: outcomes; probabilities)",
                  [f"{tag}: {c['n']} reviewed, " + (", ".join(f"{o} {n}" for o, n in c["outcomes"].items()) or
                                                    "no outcomes") + "; " + brier_line(c["brier"], t.brier_min)
                   for tag, c in d["reference_class"].items()])
    return out


def purpose_said(r, t):
    """One line once the brain has a goal or a project, whatever was asked for."""
    if not (r["goals"] or r["projects"]):
        return []
    bare = sum(not g["pages"] for g in r["goals"])
    return [f"purpose         {len(r['goals'])} goals ({bare} with no pages)   "
            f"{sum(p['status'] != 'done' for p in r['projects'])} live projects"]


def goals_said(r, t):
    return listed("goals (days left: pages behind it)",
                  [f"{'' if g['days_left'] is None else g['days_left']:>5}  {g['goal']} [{g['state']}]: "
                   f"{len(g['pages'])} pages, {g['activity']} recent"
                   + (f", missing {', '.join(g['missing'])}" if g["missing"] else "")
                   + ("  AT RISK: nothing done toward it lately" if g["at_risk"] else "") for g in r["goals"]])


def remind_said(r, t):
    i = r["intentions"]
    out = listed("reminders due", [f"{x['when']}  {x['text']}" + (f"  (since {x['since']})" if x["since"] != x["when"] else "")
                                   for x in i["due"]])
    out += listed("reminders waiting on an event", [f"{x['text']}  (when {x['when']})" for x in i["waiting"]])
    if i["repeating"]:
        out += listed("reminders that repeat", [f"{x['when']}  {x['text']}  (next {x['next']})" for x in i["repeating"]])
    if i["carried"]:
        out += listed("reminders the brain carries out itself (where each stands, then its last steps, from the log)",
                      [carried_line(x) for x in i["carried"]])
    if i["handed"]:
        out += listed("reminders handed to another program (`brain handover` has what waits, for the program to read)",
                      [f"{h['state']:<9} {h['text']}  (when {h['when']}: for {h['for']}"
                       + (f" until {h['until']}" if h["until"] else "") + f"; {h['name']})"
                       + (f"\n        reported on by {h['episode']}" if h["episode"] else "")
                       for h in i["handed"]])
    closed = i["closed"]
    if closed["done"] or closed["dropped"]:
        late = closed["late"]
        out.append(f"\nreminders closed: {closed['done']} done, {closed['dropped']} dropped"
                   + (f"; of the {len(late)} done that say when, the middle one {late[len(late) // 2]} days after "
                      f"it was due, the latest {late[-1]}" if late else ""))
    return out


def links_said(r, t):
    return listed("links that probably belong (sleep proposes; the owner agrees or not)",
                  [f"{x['score']:>6.2f}  {' ~ '.join(x['pages'])}  ({x['why']})" for x in r["link_suggestions"]])


def projects_said(r, t):
    return listed("projects (status: pages, decisions, feedback files, plan steps)",
                  [f"{p['project']} ({p['status']}): {len(p['pages'])} pages, {len(p['decisions'])} decisions, "
                   f"{len(p['feedback'])} feedback" + steps_said(p["steps"])
                   + (f", stalled {p['stalled']} day{'' if p['stalled'] == 1 else 's'}" if p["stalled"] is not None else "") for p in r["projects"]])


def steps_said(steps):
    """`, 2 of 5 steps done, next ^draft` for a project with a plan; "" for one without."""
    if not steps:
        return ""
    after = next((s for s in steps if not s["done"]), None)
    return (f", {sum(s['done'] for s in steps)} of {len(steps)} steps done"
            + (f", next {'^' + after['id'] if after['id'] else after['text']}" if after else ""))


def open_said(r, t):
    return (listed("disputed pages", r["open"]["disputed"]) + listed("contradictions (typed links)", r["open"]["contradicts"])
            + listed("tagged to-revisit", r["open"]["revisit"]))


def dormant_said(r, t):
    return listed(f"dormant candidates (unrecalled, unedited {t.dormant_days}+ days, no page in use links them)",
                  r["dormant"])


def stale_said(r, t):
    return listed("stale concepts, oldest first", [f"{x['updated']}  {x['page']}" for x in r["stale"]])


def hubs_said(r, t):
    return listed(f"hubs (inbound >= {t.hub_min} and {t.hub_factor}x average): split candidates",
                  [f"{x['inbound']:>4}  {x['page']}" for x in r["hubs"]])


def bridges_said(r, t):
    return (listed("bridges (highest betweenness" + (f", estimated from {t.bridges_sample} starting pages"
                                                     if r["bridges_estimated"] else "") + ")",
                   [f"{x['betweenness']:.3f}  {x['page']}" for x in r["bridges"]])
            + listed("cut points (removing one disconnects the graph)", r["cut_points"]))


def clusters_said(r, t):
    return (listed("clusters (size: core pages)", [f"{c['size']:>4}  {', '.join(c['core'])}" for c in r["clusters"]])
            + listed(f"schema candidates ({t.schema_min}+ concepts no insight frames; sleep proposes one tagged schema)",
                     [", ".join(c) for c in r["schema_candidates"]]))


def tags_said(r, t):
    return listed("tags in use", [f"{n:>4}  {tag}" for tag, n in r["tags"].items()])


def gaps_said(r, t):
    return listed("asked and not answered (recall named no page; most asked first)", [gap_line(g) for g in r["gaps"]])


def salience_said(r, t):
    m = r["salience"]
    levels = ", ".join(f"{level}: {n}" for level, n in m["marked"].items() if n)
    return ([f"\nsalience: {sum(m['marked'].values())} of {m['episodes']} episodes marked"
             + (f" ({levels})" if levels else "") + f"; of {m['built']['pages']} pages built on them, "
             f"{m['built']['carry']} carry a mark and {m['built']['reach']} take one from an episode"]
            + listed("marked 1 to 3 for no reason the pages show (no page a live goal or project depends on, "
                     "nothing contradicted: high stakes, or a goal since closed)", m["unexplained"])
            + listed(f"marked 4 or 5, outside every live goal, unused for {t.dormant_days}+ days "
                     "(ask whether each still matters; only the owner's answer changes it)",
                     [f"{x['last']}  {x['page']}  (salience {x['salience']})" for x in m["unasked"]]))


def sources_said(r, t):
    return (listed("sources (an author, or a site; a claim is a page built on one of its episodes)",
                   [source_line(s) for s in r["sources"]])
            + ["  it counts claims only: what a source got right says nothing of what it meant, and one or two "
               "episodes say little of a source"])


def people_said(r, t):
    return (listed("people (pages of `kind: person`; four readings of each, from the pages, never added up)",
                   [person_line(p) for p in r["people"]])
            + ["  --json names every episode a reading rests on. How a claim fared says nothing of what was "
               "meant, and no reading is a verdict on the person"])


def usage_said(r, t):
    u = r["usage"]
    out = listed("operations logged", [f"{n:>4}  {op}" for op, n in u["operations"].items()])
    out += listed("by month", [f"{m}  " + ", ".join(f"{op} {n}" for op, n in c.items()) for m, c in u["by_month"].items()])
    out += [f"never used ({kind}): {', '.join(names) or 'none'}" for kind, names in u["unused"].items()]
    c = u["checkpoint"]
    state = "done" if c["reviewed"] else "due now" if c["reached"] else "not yet"
    out.append(f"calibration checkpoint: {c['inputs']}/{c['inputs_needed']} inputs, "
               f"{c['sleeps']}/{c['sleeps_needed']} sleeps: {state}")
    out += listed(f"thresholds (a line under `## Overrides` in {TUNING_PATH} changes one, written as below; "
                  "`brain eval --set name=value` measures one first)",
                  [threshold_line(name, row) for name, row in u["thresholds"].items()])
    out += listed(f"traits (0 to 1, a line under `## Traits` in {CHARACTER_FILE}; 0.5 moves nothing, and an "
                  "override holds over a trait; `brain eval --set name=value` measures one first)",
                  [f"{name} = {row['value']}  (moves {', '.join(row['moves'])}): {row['what']}"
                   for name, row in u["traits"].items()])
    return out


def context_said(r, t):
    c = r["context"]
    row = lambda x: f"{x['bytes']:>7} {x['lines']:>6} {x['tokens_est']:>7}  {x['what']}"  # noqa: E731
    out = [f"\ncontext budget (tokens are an estimate, bytes over {BYTES_PER_TOKEN}, not a measurement)"
           f"\n  {'bytes':>7} {'lines':>6} {'~tokens':>7}  loads every session"]
    out += ["  " + row(x) for x in c["every_session"]]
    out.append(f"  {c['session_bytes']:>7} {'':>6} {c['session_tokens_est']:>7}  total")
    out.append(f"  {'bytes':>7} {'lines':>6} {'~tokens':>7}  loads on use")
    out += ["  " + row(x) for x in c["on_use"]]
    since = c["since"]
    if since:
        out.append(f"  since the snapshot of {since['date']}: every-session bytes "
                   f"{'+' if since['change'] > 0 else ''}{since['change']}"
                   + ("  GROWN: say what was added and whether it has to load every session"
                      if since["change"] > 0 else ""))
    else:
        out.append("  no earlier snapshot holds this number; `brain introspect --snapshot` records it")
    out += [f"  WARNING: {w}" for w in c["warnings"]]
    out.append("  not counted: what the harness loads before the brain; `/context` in Claude Code shows it")
    return out


def snapshot_said(r, t):
    snap = r["snapshot"]
    if not snap["since"]:
        return ["\nsnapshot recorded: the first one, nothing to compare yet"]
    moved = ", ".join(f"{k} {'+' if d > 0 else ''}{d}" for k, d in snap["changes"].items()) or "nothing moved"
    return [f"\nsnapshot recorded; since {snap['since']}: {moved}"]


# What the text holds after the summary, in the order it is printed: (the flag that asks for it, its lines).
# Each is a function of the report and of the brain's thresholds, which its headings name. None is printed
# whatever was asked for. A new view is one function and one row here: nothing else prints it.
SAID = (("queue", queue_said), ("due", due_said), ("decisions", decisions_said), (None, purpose_said),
        ("goals", goals_said), ("remind", remind_said), ("links", links_said), ("projects", projects_said),
        ("open", open_said), ("dormant", dormant_said), ("stale", stale_said), ("hubs", hubs_said),
        ("bridges", bridges_said), ("clusters", clusters_said), ("tags", tags_said), ("gaps", gaps_said),
        ("salience", salience_said), ("sources", sources_said), ("people", people_said), ("usage", usage_said),
        ("context", context_said), ("snapshot", snapshot_said))


def render(r, args):
    show = asked(args)
    t = Tuning(r["tuning"])  # the text names the brain's own thresholds
    out = summary_said(r, t)
    for flag, said in SAID:
        if flag is None or flag in show:
            out += said(r, t)
    if "overall" in r["verdicts"]:
        out.append(f"\nverdict: {r['verdicts']['overall']}")
    return "\n".join(out)
