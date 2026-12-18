"""Purpose: the owner's goals and the projects in prefrontal/, and what they keep in use.

Mixed into vaultlib.Vault; relies on its pages, edges, goals, tuning and resolve().
The reminders, which were here too, are vault_reminders.
"""
import datetime
import os
import re

from vault_model import LINK, plan_in, plan_problems, step_autonomy, step_risk

# What vaultlib hands on to the commands. The rest is for the parts, which import it from here.
__all__ = ["PurposeMixin"]

# The `focus` log line that closed a step: `focus step done <project> ^<id> -> by owner` (or `by check: ...`).
STEP_CLOSED = re.compile(r"^step done (\S+) \^([a-z0-9][a-z0-9-]*)(?:\s|$)")


class PurposeMixin:
    def links_from(self, page):
        return self.out_links.get(page, frozenset())

    def active_projects(self):
        return [p for p in self.of_type("project") if p.fields.get("status", "active") != "done"]

    def goal_state(self, goal):
        """done | dropped | stale (past its date by more than goal_stale_days) | past-due | open."""
        if goal["ended"]:
            return goal["ended"]
        if goal["due"] and (self.today - goal["due"]).days > self.tuning.goal_stale_days:
            return "stale"
        if goal["due"] and goal["due"] < self.today:
            return "past-due"
        return "open"

    def live_goals(self):
        """Goals that still direct attention: open or only just past their date."""
        return [g for g in self.goals if self.goal_state(g) in ("open", "past-due")]

    def serving(self):
        """{page: [what it serves]}: each knowledge page a live goal or a live project depends on, and their names.

        A goal's links count, and so do the links of any project a goal names or
        that is still active. A goal is named by its words; a live project that no
        live goal names is `project <name>`. Done, dropped and stale goals let go
        of their pages.
        """
        reach, named = [], set()
        for goal in self.live_goals():
            for root in sorted({self.resolve(t) for t in goal["links"]} - {None}, key=lambda p: p.rel):
                reach.append((goal["text"], root))
                named.add(root)
        reach += [(f"project {p.stem}", p) for p in self.active_projects() if p not in named]
        served = {}
        for name, root in reach:
            for page in {root} | (self.links_from(root) if root.type == "project" else set()):
                if not page.is_system and name not in served.setdefault(page, []):
                    served[page].append(name)
        return served

    def purpose(self):
        """Knowledge pages the owner's live goals and live projects depend on (serving() says which).

        Attention goes here first; nothing here fades.
        """
        return set(self.serving())

    def activity(self, pages, days=None):
        """How much happened to these pages in the last `days` (the brain's activity_days): edits (by `updated:`)
        plus recalls naming them."""
        days = self.tuning.activity_days if days is None else days
        since = self.today - datetime.timedelta(days=days)
        edits = sum(1 for p in pages if p.updated and since < p.updated <= self.today)
        recalls = sum(1 for p in pages for d in self.recall_dates.get(p, []) if since < d <= self.today)
        return edits + recalls

    def goal_report(self):
        """Each goal with its date, the pages behind it, what is missing, and whether it is slipping.

        `at_risk`: open, due within goal_slip_days, and nothing behind it was
        edited or recalled in the last activity_days. A prediction from the log,
        not from the world: it says the brain shows no work toward the goal.
        """
        out = []
        for goal in self.goals:
            linked = [self.resolve(t) for t in goal["links"]]
            pages = set()
            for p in linked:
                if p is not None:
                    pages |= self.links_from(p) if p.type == "project" else {p}
            pages = sorted((p for p in pages if not p.is_system), key=lambda p: p.rel)
            state = self.goal_state(goal)
            days_left = (goal["due"] - self.today).days if goal["due"] else None
            recent = self.activity(pages + [p for p in linked if p is not None and p.type == "project"])
            out.append({"goal": goal["text"], "state": state,
                        "due": goal["due"].isoformat() if goal["due"] else None,
                        "days_left": days_left,
                        "projects": [p.stem for p in linked if p is not None and p.type == "project"],
                        "pages": [p.rel for p in pages],
                        "missing": [t for t, p in zip(goal["links"], linked) if p is None],
                        "activity": recent,
                        "at_risk": state == "open" and days_left is not None
                        and days_left <= self.tuning.goal_slip_days
                        and recent == 0})
        return out

    def plans(self):
        """{project page: {start, steps}} for each project page with a `## Plan` (vault_model.plan_in)."""
        out = {}
        for proj in self.of_type("project"):
            start, steps = plan_in(proj.text)
            if steps or start:
                out[proj] = {"start": start, "steps": steps}
        return out

    def steps_closed(self):
        """{(project, id): day} of the last `focus step done` line for each step the log says was closed."""
        out = {}
        for e in self.events:
            closed = STEP_CLOSED.match(e.what) if e.op == "focus" and e.day else None
            if closed:
                out[(closed.group(1), closed.group(2))] = e.day
        return out

    def plan_report(self):
        """Each plan of a project that is not done: its steps, the next open one, and how long since one closed.

        [{project, page, start, steps, open, done, next, last_closed, since, days, stalled}]. A step's day
        is its `focus step done` log line's; one ticked by hand has none, and the page's `updated:`
        stands for it. `since` is the last step closed, else the plan's start (its heading's date, else
        the project's `created:`); `days` counts from it. A plan with an open step and `stall_days`
        or more of them has stalled. Stalled plans come first, the quietest first; then the rest.
        """
        closed, out = self.steps_closed(), []
        live = [(proj, plan) for proj, plan in self.plans().items()
                if proj.fields.get("status", "active") != "done" and plan["steps"]]
        for proj, plan in live:
            steps = plan["steps"]
            days_closed = [closed.get((proj.stem, s["id"])) or proj.updated for s in steps if s["done"]]
            last = max((d for d in days_closed if d), default=None)
            since = last or plan["start"] or proj.came or self.today
            open_steps = [s for s in steps if not s["done"]]
            days = (self.today - since).days
            out.append({"project": proj.stem, "page": proj.rel, "start": plan["start"], "steps": steps,
                        "open": len(open_steps), "done": len(steps) - len(open_steps),
                        "next": open_steps[0] if open_steps else None, "last_closed": last, "since": since,
                        "days": days, "stalled": bool(open_steps) and days >= self.tuning.stall_days})
        return sorted(out, key=lambda p: (not p["stalled"], -p["days"] if p["stalled"] else 0, p["project"]))

    def step_problems(self):
        """`<page>: <problem>` for each plan step that cannot be named (no id, or an id another step has too), that
        says what it is wrongly (plan_problems), or whose `spec:` names a page that is no spec. A spec link that
        reaches no page at all is a broken link, which the link check names."""
        out = []
        for proj, plan in sorted(self.plans().items(), key=lambda kv: kv[0].rel):
            out += [f"{proj.rel}: {problem}" for problem in plan_problems(plan["steps"])]
            for step in plan["steps"]:
                named = LINK.fullmatch(str(step.get("spec") or ""))
                target = self.resolve(named.group(1)) if named else None
                if target is not None and target.type != "spec":
                    out.append(f"{proj.rel}: line {step['line']}: `spec:` names {target.rel}, a {target.type} page, "
                               "not a spec")
        return out

    def project_report(self):
        """Each project with its goal, the pages it uses, the decisions that name it, its plan's steps, and how
        many days its plan has stalled (None when it has not: plan_report)."""
        out, stalled = [], {p["project"]: p["days"] for p in self.plan_report() if p["stalled"]}
        for proj in self.of_type("project"):
            decisions = sorted((a for a in self.in_links[proj] if a.type == "decision"), key=lambda p: p.rel)
            feedback = os.path.join(os.path.dirname(proj.path), "feedback")
            out.append({"project": proj.stem, "status": proj.fields.get("status", "active"),
                        "goal": proj.fields.get("goal", ""), "due": proj.fields.get("due", ""),
                        "pages": sorted(p.rel for p in self.links_from(proj) if not p.is_system),
                        "decisions": [{"page": d.rel, "status": d.fields.get("status"),
                                       "outcome": d.fields.get("outcome")} for d in decisions],
                        "feedback": sorted(f for f in os.listdir(feedback) if not f.startswith("."))
                        if os.path.isdir(feedback) else [],
                        "steps": [{"id": s["id"], "text": s["text"], "done": s["done"],
                                   "checks": [list(c) for c in s["checks"]], "line": s["line"],
                                   "risk": step_risk(s), "autonomy": step_autonomy(s), "spec": s["spec"]}
                                  for s in plan_in(proj.text)[1]],
                        "stalled": stalled.get(proj.stem)})
        return out

    def goal_link_problems(self):
        """(goal, target) for goal links that reach no page and are not listed under the index's Gaps."""
        known_gaps = set().union(*(p.gap_targets for p in self.pages))
        return [(g["text"], t) for g in self.goals for t in g["links"]
                if self.resolve(t) is None and t.lower() not in known_gaps]
