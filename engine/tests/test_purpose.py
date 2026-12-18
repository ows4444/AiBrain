"""Purpose: projects as pages, owner goals, and the frozen expectation of a decision. Run: brain test"""
import json
import os
import re
import subprocess
import unittest
from unittest import mock

from support import DECIDED, ENGINE, TODAY, TempBrain, VALID, ago, page, project, run_brain, vaultlib


class Purpose(TempBrain):
    """Working memory and goals: projects are pages, goals mark what is in use."""

    def owner(self, *goals):
        self.write("CLAUDE.md", "# Brain\n\n## Owner\n\nA writer.\n\n### Goals\n\n" + "\n".join(goals)
                   + "\n\n## Tags\n\n`disputed`\n")

    def check(self):
        r = run_brain(self.root, "check", "--json")
        return r.returncode, json.loads(r.stdout)

    def test_owner_file_holds_the_goals_and_opens_the_briefing(self):
        self.write("CLAUDE.md", "# Brain\n\n## Owner\n\n### Goals\n\n- The old place -> [[gone]]\n\n## Tags\n\n`disputed`\n")
        self.write("OWNER.md", "# Owner\n\nA note on how this file is used,\nover two lines.\n\n- A writer.\n"
                               "- Talk to them plainly.\n\n## Goals\n\n- Ship the book by 2030-01-01 -> [[missing-page]]\n")
        self.assertEqual([g["text"] for g in vaultlib.owner_goals(self.root)], ["Ship the book"])
        self.assertEqual(vaultlib.owner_file(self.root), "OWNER.md")
        out = self.run_hook("wake_up.py", {}).stdout
        self.assertTrue(out.startswith("Owner (OWNER.md):\n  - A writer.\n  - Talk to them plainly.\nGoals:\n"
                                       "  - Ship the book by 2030-01-01 -> [[missing-page]]\nToday: "), out)
        check = run_brain(self.root, "check", "--json")
        self.assertIn({"page": "OWNER.md > Goals > Ship the book", "target": "missing-page"},
                      json.loads(check.stdout)["broken"])
        os.remove(os.path.join(self.root, "OWNER.md"))  # a brain from before the file: the root file's section
        self.assertEqual([g["text"] for g in vaultlib.owner_goals(self.root)], ["The old place"])
        self.assertNotIn("Owner (", self.run_hook("wake_up.py", {}).stdout)

    def test_project_is_a_page_named_after_its_folder(self):
        self.write("prefrontal/launch/CLAUDE.md", project("Depends on [[pricing]] and [[nowhere]]."))
        self.write("cortex/concepts/pricing.md", page("concept", **VALID))
        self.write("cortex/decisions/raise.md", page("decision", "For [[launch]].", status="open", **DECIDED))
        v = self.brain()
        launch = v.resolve("launch")
        self.assertEqual((launch.type, launch.stem, launch.is_system), ("project", "launch", True))
        self.assertNotIn(launch, v.knowledge)  # not long-term memory: no graph metrics
        code, report = self.check()
        self.assertEqual((code, report["broken"]), (1, [{"page": "prefrontal/launch/CLAUDE.md", "target": "nowhere"}]))
        self.assertEqual(v.project_report()[0]["decisions"],
                         [{"page": "cortex/decisions/raise.md", "status": "open", "outcome": None}])

    def test_template_project_passes_check(self):
        import shutil
        shutil.copytree(os.path.join(ENGINE, "templates", "project"), os.path.join(self.root, "prefrontal", "x"))
        self.assertEqual(self.check()[0], 0)
        self.assertEqual(self.brain().resolve("x").type, "project")

    def test_live_project_and_goals_keep_pages_from_fading(self):
        old = ago(400)
        for name in ("used", "goal-page", "released", "faded"):
            self.write(f"cortex/concepts/{name}.md", page("concept", updated=old))
        self.write("prefrontal/live/CLAUDE.md", project("[[used]]"))
        self.write("prefrontal/old/CLAUDE.md", project("[[released]]", status="done"))
        self.owner("- Learn pricing by 2027-01-01 -> [[goal-page]]")
        v = self.brain()
        self.assertEqual({p.stem for p in v.purpose()}, {"used", "goal-page"})
        self.assertEqual(sorted(p.stem for p in v.dormant_candidates()), ["faded", "released"])

    def test_goals_parse_and_report(self):
        self.write("cortex/concepts/pricing.md", page("concept", **VALID))
        self.write("cortex/concepts/via-project.md", page("concept", **VALID))
        self.write("prefrontal/launch/CLAUDE.md", project("[[via-project]]"))
        self.owner("- Ship the course by 2027-01-01 -> [[launch]], [[pricing]]",
                   "- Read more", "* Learn Go by 2026-12-01 -> [[golang]]", "not a goal line")
        goals = {g["goal"]: g for g in self.brain().goal_report()}
        self.assertEqual(set(goals), {"Ship the course", "Read more", "Learn Go"})
        ship = goals["Ship the course"]
        self.assertEqual((ship["due"], ship["days_left"], ship["projects"]), ("2027-01-01", 90, ["launch"]))
        self.assertEqual(ship["pages"], ["cortex/concepts/pricing.md", "cortex/concepts/via-project.md"])
        self.assertEqual((goals["Read more"]["due"], goals["Read more"]["pages"]), (None, []))
        self.assertEqual(goals["Learn Go"]["missing"], ["golang"])

    def test_goals_outside_owner_are_ignored(self):
        self.write("CLAUDE.md", "# Brain\n\n## Owner\n\nx\n\n## Notes\n\n### Goals\n\n- not mine\n")
        self.assertEqual(self.brain().goals, [])

    def test_rehearsal_includes_insights_and_puts_goals_first(self):
        self.write("cortex/concepts/very-overdue.md", page("concept", updated=ago(50)))
        self.write("cortex/concepts/for-goal.md", page("concept", updated=ago(5)))
        self.write("cortex/insights/pattern.md", page("insight", updated=ago(20)))
        self.owner("- Win -> [[for-goal]]")
        self.assertEqual([p.stem for p in self.brain().due_for_rehearsal()], ["for-goal", "very-overdue", "pattern"])

    def test_introspect_goals_and_projects(self):
        self.write("prefrontal/launch/CLAUDE.md", project())
        self.owner("- Ship -> [[launch]]")
        out = run_brain(self.root, "introspect", "--goals", "--projects", check=True).stdout
        self.assertIn("1 goals (1 with no pages)", out)
        self.assertIn("launch (active): 0 pages, 0 decisions, 0 feedback", out)


class PlanSteps(TempBrain):
    """B1.1: the steps under a project's `## Plan` are read, each with its id, state, checks and line."""

    PLAN = """
## Plan 2026-12-01

The steps, in order. A box in prose is no step: - [ ] this one.

- [x] Pick a printer ^printer
  - exists: outputs/quote.pdf
- [ ] Write the report ^report
  - exists: outputs/report.md
  - contains: outputs/report.md "## Results"
  - a note, not a check
  - commit: "publish report"
  - status: [[pricing]] reviewed
  - [ ] an indented box is part of the step above
* [X] Order paper  ^paper
- [ ] Send it

Notes after the steps.
  - exists: belongs/to/no-step.md

```
- [ ] a box in a fence ^fenced
```

## Current state

- [ ] a box under another heading ^elsewhere
"""

    def test_a_plan_is_its_steps_in_page_order(self):
        self.write("prefrontal/launch/CLAUDE.md", project(self.PLAN))
        self.write("prefrontal/quiet/CLAUDE.md", project("## Current state\n\nNothing planned.\n", title="Quiet"))
        v = self.brain()
        plans = {p.stem: plan for p, plan in v.plans().items()}
        self.assertEqual(list(plans), ["launch"])  # a project with no ## Plan has none
        plan = plans["launch"]
        self.assertEqual(plan["start"].isoformat(), "2026-12-01")
        self.assertEqual([(s["id"], s["text"], s["done"]) for s in plan["steps"]],
                         [("printer", "Pick a printer", True), ("report", "Write the report", False),
                          ("paper", "Order paper", True), (None, "Send it", False)])
        self.assertEqual(plan["steps"][1]["checks"], [("exists", "outputs/report.md"),
                                                      ("contains", 'outputs/report.md "## Results"'),
                                                      ("commit", '"publish report"'), ("status", "[[pricing]] reviewed")])
        self.assertEqual(plan["steps"][3]["checks"], [])  # the check under prose belongs to no step
        with open(os.path.join(self.root, "prefrontal/launch/CLAUDE.md"), encoding="utf-8") as fh:
            lines = fh.read().splitlines()
        self.assertTrue(all(lines[s["line"] - 1].lstrip("-* ").startswith("[") for s in plan["steps"]))
        self.assertEqual(vaultlib.plan_in("## Plan\n\n- [ ] one ^a\n")[0], None)  # no date: none
        out = run_brain(self.root, "introspect", "--projects", check=True).stdout
        self.assertIn("launch (active): 0 pages, 0 decisions, 0 feedback, 2 of 4 steps done, next ^report", out)
        report = json.loads(run_brain(self.root, "introspect", "--projects", "--json", check=True).stdout)["projects"]
        self.assertEqual(report[0]["steps"][0], {"id": "printer", "text": "Pick a printer", "done": True,
                                                 "checks": [["exists", "outputs/quote.pdf"]], "line": 13,
                                                 "risk": "low", "autonomy": "hotl", "spec": None})
        self.assertNotIn("steps done", out.split("launch (active)")[1].split("\n")[1])  # quiet: no plan, nothing said

    def test_check_names_a_step_with_no_id_and_an_id_two_steps_share(self):
        self.write("prefrontal/launch/CLAUDE.md", project(
            "## Plan\n\n- [ ] One ^draft\n- [ ] Two ^Draft\n- [x] Three ^draft\n- [ ] Four ^ok\n"))
        r = run_brain(self.root, "check", "--json")
        self.assertEqual(json.loads(r.stdout)["steps"], [
            "prefrontal/launch/CLAUDE.md: line 11: a step with no id (end it with ^ and a name in lowercase, such as "
            "^outline): Two ^Draft",
            "prefrontal/launch/CLAUDE.md: ^draft: 2 steps share it (lines 10, 12)"])
        self.assertEqual(r.returncode, 0, r.stdout)  # reported, not failed: the plan is the owner's page
        self.assertIn("plan steps that cannot be named (a step under ## Plan ends in its own ^id): 2",
                      run_brain(self.root, "check").stdout)
        v = self.brain()
        self.assertEqual(v.plans()[v.resolve("launch")]["steps"][3]["text"], "Four")
        r = run_brain(self.root, "introspect", "--projects", check=True).stdout
        self.assertIn("1 of 4 steps done, next ^draft", r)
        self.write("prefrontal/launch/CLAUDE.md", project("## Plan\n\n- [x] One ^a\n- [ ] Two\n"))
        self.assertIn("1 of 2 steps done, next Two", run_brain(self.root, "introspect", "--projects", check=True).stdout)
        self.write("prefrontal/launch/CLAUDE.md", project("## Plan\n\n- [x] One ^a\n"))
        self.assertIn("1 of 1 steps done\n", run_brain(self.root, "introspect", "--projects", check=True).stdout + "\n")

    def test_the_project_template_has_a_plan_with_a_step_that_checks_clean(self):
        with open(os.path.join(ENGINE, "templates", "project", "CLAUDE.md"), encoding="utf-8") as fh:
            text = fh.read()
        start, steps = vaultlib.plan_in(text)
        self.assertEqual([(s["id"], s["done"]) for s in steps], [("first", False)])
        self.assertEqual(vaultlib.plan_problems(steps), [])


class NextStep(TempBrain):
    """B1.2: `brain next`, one line for each plan with an open step, the stalled first."""

    def plan(self, name, steps, created=None, updated=None, status="active", heading="## Plan"):
        dates = dict(created=created or ago(40), updated=updated or ago(40))
        self.write(f"prefrontal/{name}/CLAUDE.md", project(f"{heading}\n\n{steps}\n", title=name.title(),
                                                         status=status, **dates))

    def test_each_plan_names_its_next_step_and_the_stalled_come_first(self):
        # Moving: a step closed two days ago, by the owner, through the log.
        self.plan("book", "- [x] Outline ^outline\n- [ ] Draft chapter three ^ch3\n- [ ] Edit ^edit")
        # Stalled: the last step was ticked by hand, so the page's updated: is its day, 12 days ago.
        self.plan("launch", "- [x] Pick a printer ^printer\n- [ ] Write the report", updated=ago(12))
        # Stalled longer: nothing closed in the 20 days since the heading's date.
        self.plan("move", "- [ ] Find a van ^van", heading=f"## Plan {ago(20)}")
        # Just started: nothing closed, three days since the project was made.
        self.plan("garden", "- [ ] Buy seeds ^seeds", created=ago(3), updated=ago(3))
        self.plan("shed", "- [x] Build it ^build")                    # every step done
        self.plan("old", "- [ ] Never ^never", status="done")          # a done project has no plan to move
        self.write("prefrontal/quiet/CLAUDE.md", project("## Current state\n\nNo plan.\n", title="Quiet"))
        self.log(f"{ago(30)} focus step done book ^outline -> by owner",
                 f"{ago(2)} focus step done book ^outline -> by owner",  # closed again later: the last line counts
                 f"{ago(1)} focus something else -> none")
        r = run_brain(self.root, "next", "--json", today=TODAY)
        result = json.loads(r.stdout)
        self.assertEqual([(p["project"], p["next"]["id"], p["days"], p["stalled"]) for p in result["plans"]],
                         [("move", "van", 20, True), ("launch", None, 12, True), ("book", "ch3", 2, False),
                          ("garden", "seeds", 3, False)])
        self.assertEqual(result["finished"], ["shed"])
        self.assertEqual((result["plans"][2]["last_closed"], result["plans"][2]["open"], result["plans"][2]["done"]),
                         (ago(2), 2, 1))
        self.assertEqual(result["plans"][0]["last_closed"], None)
        self.assertEqual(result["plans"][0]["since"], ago(20))
        out = run_brain(self.root, "next", today=TODAY).stdout.splitlines()
        self.assertEqual(out, [
            f"next, {TODAY.isoformat()}: 4 plans with an open step, 2 stalled (no step closed for 7 days or more)",
            "  move    ^van     Find a van  (stalled: no step closed yet, 20 days since it started; 0 of 1 done)",
            "  launch  (no id)  Write the report  (stalled: no step closed for 12 days; 1 of 2 done)",
            "  book    ^ch3     Draft chapter three  (last step closed 2 days ago; 1 of 3 done)",
            "  garden  ^seeds   Buy seeds  (no step closed yet, 3 days since it started; 0 of 1 done)",
            "every step done: shed"])
        # The digest and the project report say which plans stalled, and for how long.
        stalled = json.loads(run_brain(self.root, "tend", "--check", "--json", today=TODAY).stdout)["stalled"]
        self.assertEqual(stalled, [{"project": "move", "step": "van", "text": "Find a van", "days": 20},
                                   {"project": "launch", "step": None, "text": "Write the report", "days": 12}])
        tend = run_brain(self.root, "tend", "--check", today=TODAY).stdout
        self.assertIn("  plans stalled     2: move: ^van (20 days), launch: Write the report (12 days)  "
                      "(brain next: close a step, or change the plan)", tend)
        projects = run_brain(self.root, "introspect", "--projects", today=TODAY).stdout
        self.assertIn("launch (active): 0 pages, 0 decisions, 0 feedback, 1 of 2 steps done, next Write the report, "
                      "stalled 12 days\n", projects)
        self.assertIn("book (active): 0 pages, 0 decisions, 0 feedback, 1 of 3 steps done, next ^ch3\n", projects)
        # stall_days is the brain's to set: at 30, nothing here has stalled.
        v = vaultlib.Vault(self.root, today=TODAY, tuning={"stall_days": 30})
        self.assertEqual([p["stalled"] for p in v.plan_report()], [False] * 5)

    def test_with_no_open_step_it_says_so(self):
        self.assertEqual(run_brain(self.root, "next", today=TODAY).stdout.strip(),
                         f"next, {TODAY.isoformat()}: no plan has an open step")
        self.plan("one", "- [ ] Only ^only", created=ago(1), updated=ago(1))
        self.assertEqual(run_brain(self.root, "next", today=TODAY).stdout.splitlines(),
                         [f"next, {TODAY.isoformat()}: 1 plan with an open step",
                          "  one  ^only  Only  (no step closed yet, 1 day since it started; 0 of 1 done)"])
        self.plan("shed", "- [x] Build it ^build")
        self.plan("one", "- [x] Only ^only", created=ago(1), updated=ago(1))
        self.assertEqual(run_brain(self.root, "next", today=TODAY).stdout.strip(),
                         f"next, {TODAY.isoformat()}: no plan has an open step (one, shed: every step done)")


class StepsKeepTheirPages(TempBrain):
    """B1.5: a page an open step links is one the project depends on: it never fades and is rehearsed first."""

    def test_a_page_an_open_step_links_is_kept_and_asked_first_until_the_project_is_done(self):
        old = dict(created=ago(400), updated=ago(400))
        for name in ("spacing", "lone"):
            self.write(f"cortex/concepts/{name}.md", page("concept", f"About {name}, at some length here.\n",
                                                          title=name.title(), status="established",
                                                          summary=f"{name}.", **old))
        steps = "## Plan\n\n- [x] Read up ^read\n- [ ] Revise [[spacing]] ^revise\n"
        self.write("prefrontal/exam/CLAUDE.md", project(steps, title="Exam", **old))
        self.log(f"{ago(300)} recall rehearse fully -> [[spacing]]", f"{ago(300)} recall rehearse fully -> [[lone]]")
        v = self.brain()
        self.assertEqual([p.stem for p in v.dormant_candidates()], ["lone"])  # the open step's page does not fade
        self.assertEqual([p.stem for p in v.due_for_rehearsal()], ["spacing", "lone"])  # first, though as due as the other
        self.assertEqual(v.serving()[v.resolve("spacing")], ["project exam"])
        self.write("prefrontal/exam/CLAUDE.md", project(steps, title="Exam", status="done", **old))
        v = self.brain()
        self.assertEqual([p.stem for p in v.dormant_candidates()], ["lone", "spacing"])  # done: it lets go
        self.assertEqual([p.stem for p in v.due_for_rehearsal()], ["lone", "spacing"])


class StepChecks(TempBrain):
    """B1.4: a step closes when every check under it holds, or on the owner's word; never on an agent's."""

    def setUp(self):
        super().setUp()
        self.write("cortex/decisions/pricing.md", page("decision", "## Expected\n- [hypothesis] It holds.\n",
                                                       **dict(DECIDED, status="open")))
        self.log()

    def plan(self, steps, heading=f"## Plan {ago(5)}"):
        return self.write("prefrontal/launch/CLAUDE.md", project(f"{heading}\n\n{steps}\n", title="Launch",
                                                                 created=ago(30), updated=ago(30)))

    def step(self, *args):
        r = run_brain(self.root, "step", *args, "--json", today=TODAY)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def text(self, rel="prefrontal/launch/CLAUDE.md"):
        with open(os.path.join(self.root, rel), encoding="utf-8") as fh:
            return fh.read()

    def logged(self):
        """The focus lines of the log, each without its time of day (the clock's, not the test's)."""
        return [re.sub(r"^(\S+) \d\d:\d\d ", r"\1 ", line) for line in self.text("hippocampus/log.md").splitlines()
                if " focus " in line]

    def git(self, *args, **env):
        subprocess.run(["git", "-C", self.root, "-c", "user.name=t", "-c", "user.email=t@t", *args],
                       capture_output=True, check=True, env=dict(os.environ, **env))

    def test_a_step_closes_when_every_check_holds_and_not_before(self):
        self.plan("- [ ] Write the report ^report\n"
                  "  - exists: outputs/report.md\n"
                  '  - contains: outputs/report.md "## results"\n'
                  "  - status: [[pricing]] decided\n"
                  "- [ ] Tell people ^tell\n"
                  "- [ ] Print it ^print\n"
                  "  - exists: outputs/print.pdf")
        r = self.step("check")
        self.assertEqual(r["closed"], [])
        report = r["steps"][0]
        self.assertEqual([(c["kind"], c["holds"], c["why"]) for c in report["checks"]],
                         [("exists", False, "not there"), ("contains", False, "not there"),
                          ("status", False, "its status is open")])
        self.assertEqual([s["step"] for s in r["steps"]], ["report", "print"])  # a step with no check is the owner's
        out = run_brain(self.root, "step", "check", today=TODAY).stdout
        self.assertIn("open: launch ^report: exists outputs/report.md (not there); contains outputs/report.md "
                      '"## results" (not there); status [[pricing]] decided (its status is open)', out)
        self.write("prefrontal/launch/outputs/report.md", "# Report\n\nNo findings yet.\n")
        self.assertEqual(self.step("check")["steps"][0]["checks"][1]["why"], "the text is not in it")
        self.write("prefrontal/launch/outputs/report.md", "# Report\n\n## Results\n\nIt sold.\n")
        self.write("prefrontal/launch/outputs/print.pdf", "pdf")
        self.write("cortex/decisions/pricing.md", page("decision", "## Expected\n- [hypothesis] It holds.\n",
                                                       **dict(DECIDED, status="decided", review="2027-01-01",
                                                              revisit_if="x")))
        dry = self.step("check", "--dry-run")
        self.assertEqual([c["step"] for c in dry["closed"]], ["report", "print"])
        self.assertIn("- [ ] Write the report ^report", self.text())  # a dry run writes nothing
        self.assertEqual(self.logged(), [])
        out = run_brain(self.root, "step", "check", today=TODAY).stdout.splitlines()
        self.assertEqual([line for line in out if not line.startswith("  ")],
                         ["closed by its checks: launch ^report Write the report",
                          "closed by its checks: launch ^print Print it"])
        text = self.text()
        self.assertIn("- [x] Write the report ^report", text)
        self.assertIn("- [x] Print it ^print", text)
        self.assertIn("- [ ] Tell people ^tell", text)
        self.assertIn(f"updated: {TODAY.isoformat()}", text)
        self.assertEqual(self.logged(), [
            f'{TODAY.isoformat()} focus step done launch ^report -> by check: exists outputs/report.md; contains '
            'outputs/report.md "## results"; status [[pricing]] decided',
            f"{TODAY.isoformat()} focus step done launch ^print -> by check: exists outputs/print.pdf"])
        nxt = json.loads(run_brain(self.root, "next", "--json", today=TODAY).stdout)["plans"][0]
        self.assertEqual((nxt["next"]["id"], nxt["last_closed"], nxt["stalled"]), ("tell", TODAY.isoformat(), False))
        self.assertEqual(run_brain(self.root, "check", "--json").returncode, 0)  # the page it wrote checks clean
        self.assertIn("no open step has a check", run_brain(self.root, "step", "check", today=TODAY).stdout)

    def test_a_check_reads_only_inside_the_brain_and_never_a_key(self):
        self.write("prefrontal/launch/.env", "TOKEN=x\n")
        self.write("prefrontal/launch/keys/server.pem", "x\n")
        self.plan("- [ ] Ship ^ship\n"
                  "  - exists: ../../../outside.txt\n"
                  "  - exists: .env\n"
                  '  - contains: keys/server.pem "x"\n'
                  "  - contains: no quotes here\n"
                  "  - commit: no quotes\n"
                  "  - status: pricing open\n"
                  "  - status: [[nowhere]] open")
        whys = [c["why"] for c in self.step("check")["steps"][0]["checks"]]
        self.assertEqual(whys, [
            "../../../outside.txt is outside the brain; a check reads only inside it",
            ".env is hidden or named like a key; a check never reads it",
            "keys/server.pem is hidden or named like a key; a check never reads it",
            'write it as: contains: <path> "<text>"', 'write it as: commit: "<text>"',
            "write it as: status: [[page]] <value>", "[[nowhere]] is not a page"])
        self.assertEqual(self.logged(), [])

    def test_a_commit_check_reads_the_messages_since_the_plan_started(self):
        self.plan('- [ ] Publish ^publish\n  - commit: "Publish the report"')
        self.assertEqual(self.step("check")["steps"][0]["checks"][0]["why"],
                         "the brain is not a git repository with commits")
        self.git("init", "-q")
        self.git("add", "-A")
        before = f"{ago(10)}T12:00:00"  # before the plan started: it does not count
        self.git("commit", "-qm", "publish the report", GIT_COMMITTER_DATE=before, GIT_AUTHOR_DATE=before)
        self.assertEqual(self.step("check")["steps"][0]["checks"][0]["why"], f"no commit since {ago(5)} says it")
        self.write("motor/note.md", "x\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "Notes\n\nThis commit publishes the report.")
        self.assertEqual(self.step("check")["steps"][0]["checks"][0]["why"], f"no commit since {ago(5)} says it")
        self.git("commit", "-q", "--allow-empty", "-m", "PUBLISH THE REPORT, at last")
        self.assertEqual([c["step"] for c in self.step("check")["closed"]], ["publish"])

    def test_the_owner_closes_and_reopens_a_step_and_a_reopened_one_stays_open_until_its_checks_change(self):
        self.write("prefrontal/launch/outputs/report.md", "done\n")
        self.plan("- [ ] Write the report ^report\n  - exists: outputs/report.md\n- [ ] Tell people ^tell")
        r = self.step("done", "launch", "^tell")
        self.assertEqual(self.logged(), [f"{TODAY.isoformat()} focus step done launch ^tell -> by owner"])
        self.assertIn("- [x] Tell people ^tell", self.text())
        self.step("check")
        self.assertIn("- [x] Write the report ^report", self.text())
        r = self.step("reopen", "launch", "report")
        self.assertRegex(r["closed"][0]["line"], r"focus step reopen launch \^report -> by owner \(checks [0-9a-f]{8}\)$")
        self.assertIn("- [ ] Write the report ^report", self.text())
        r = self.step("check")  # the owner reopened it: its check still holds, and it stays open
        self.assertEqual((r["closed"], r["steps"][0]["held_back"]),
                         ([], "the owner reopened it, and its checks have not changed since"))
        self.assertIn("open: launch ^report: every check holds, but the owner reopened it",
                      run_brain(self.root, "step", "check", today=TODAY).stdout)
        text = self.text().replace("  - exists: outputs/report.md", "  - exists: outputs/report.md\n"
                                   '  - contains: outputs/report.md "done"')
        self.write("prefrontal/launch/CLAUDE.md", text)  # the owner changed its checks: a check may close it again
        self.assertEqual([c["step"] for c in self.step("check")["closed"]], ["report"])
        self.step("reopen", "launch", "report")
        self.step("done", "launch", "report")  # the owner's word closes it whatever the checks
        self.assertIn("- [x] Write the report ^report", self.text())
        dry = run_brain(self.root, "step", "reopen", "launch", "report", "--dry-run", today=TODAY).stdout
        self.assertTrue(dry.startswith("would be reopened: launch ^report Write the report\n  would log: "), dry)
        self.assertIn("- [x] Write the report ^report", self.text())

    def test_a_page_with_no_updated_field_has_every_step_ticked_on_its_own_line(self):
        # Setting updated: on a page that had none adds a line: a step found by an old line number was then missed,
        # and logged as closed all the same.
        self.write("prefrontal/launch/outputs/a.md", "x\n")
        self.write("prefrontal/launch/CLAUDE.md", "---\ntitle: Launch\ntype: project\nstatus: active\n---\n\n## Plan\n\n"
                   "- [ ] One ^one\n  - exists: outputs/a.md\n- [ ] Two ^two\n- [ ] Three ^three\n"
                   "  - exists: outputs/a.md\n")
        self.assertEqual([c["step"] for c in self.step("check")["closed"]], ["one", "three"])
        self.assertEqual(self.text(), f"---\ntitle: Launch\ntype: project\nstatus: active\nupdated: {TODAY.isoformat()}\n"
                         "---\n\n## Plan\n\n- [x] One ^one\n  - exists: outputs/a.md\n- [ ] Two ^two\n"
                         "- [x] Three ^three\n  - exists: outputs/a.md\n")

    def test_a_page_with_no_frontmatter_is_ticked_and_git_that_cannot_run_holds_nothing(self):
        import steps
        self.assertEqual(steps.ticked("## Plan\n\n- [ ] One ^a\n", "a", True, TODAY), "## Plan\n\n- [x] One ^a\n")
        with mock.patch.object(steps.subprocess, "run", side_effect=OSError("no git")):
            self.assertEqual(steps.committed(self.root, TODAY, "x"), (False, "git could not be run"))

    def test_what_it_refuses(self):
        self.plan("- [ ] One ^a\n- [ ] Two ^a\n- [x] Three ^done\n- [ ] Four ^open\n- [ ] Five\n  - exists: CLAUDE.md")
        self.write("prefrontal/old/CLAUDE.md", project("## Plan\n\n- [ ] Never ^never\n  - exists: CLAUDE.md\n",
                                                       title="Old", status="done"))
        for args, why in ((["check", "launch"], "it takes no project or id"),
                          (["done", "launch"], "give the project and the step's id"),
                          (["done", "nowhere", "a"], "no project named 'nowhere'"),
                          (["done", "pricing", "a"], "no project named 'pricing'"),
                          (["done", "launch", "missing"], "launch has no step ^missing under its ## Plan"),
                          (["done", "launch", "a"], "launch has 2 steps ^a"),
                          (["done", "launch", "done"], "^done of launch is closed already"),
                          (["reopen", "launch", "open"], "^open of launch is open already")):
            r = run_brain(self.root, "step", *args, today=TODAY)
            self.assertEqual(r.returncode, 1, args)
            self.assertIn(why, r.stderr, args)
        self.write("prefrontal/launch/CLAUDE.md", self.text().replace("- [ ] Two ^a\n", "- [ ] Two ^a\n  - exists: CLAUDE.md\n"))
        r = self.step("check")  # no id, or one another step shares: never closed by a check; a done project is not read
        self.assertEqual(([s["held_back"] for s in r["steps"]], r["closed"]),
                         (["another step has the id ^a too (`brain check` names both)", "it has no id"], []))


class ProtectExpected(TempBrain):
    BODY = "## Expected\nFew customers leave.\n\n## Outcome\n\n## Lessons\n"

    def decision(self, status, body=None):
        extra = dict(review="2026-12-01") if status != "open" else {}
        return self.write("cortex/decisions/raise.md", page("decision", self.BODY if body is None else body,
                                                            status=status, **dict(DECIDED, **extra)))

    def guard(self, tool, **args):
        return self.run_hook("protect_expected.py", {"tool_name": tool, "tool_input": args}).returncode

    def test_decided_expectation_is_frozen(self):
        path = self.decision("decided")
        self.assertEqual(self.guard("Edit", file_path=path, old_string="Few customers", new_string="Many customers"), 2)
        self.assertEqual(self.guard("MultiEdit", file_path="cortex/decisions/raise.md",
                                  edits=[{"old_string": "leave.", "new_string": "leave, maybe."}]), 2)
        self.assertEqual(self.guard("Write", file_path=path, content=page("decision", "## Expected\nAll good.\n")), 2)

    def test_quoted_status_is_still_frozen(self):
        path = self.decision('"decided"')
        self.assertEqual(self.guard("Edit", file_path=path, old_string="Few customers", new_string="Many customers"), 2)

    def test_status_in_the_body_freezes_nothing(self):
        path = self.decision("open", body="status: decided\n\n" + self.BODY)
        self.assertEqual(self.guard("Edit", file_path=path, old_string="Few customers", new_string="Many customers"), 0)

    def test_other_sections_and_whitespace_may_change(self):
        path = self.decision("reviewed")
        self.assertEqual(self.guard("Edit", file_path=path, old_string="## Outcome\n", new_string="## Outcome\nThey stayed.\n"), 0)
        self.assertEqual(self.guard("Edit", file_path=path, old_string="Few customers leave.",
                                  new_string="Few customers\nleave."), 0)

    def test_open_or_empty_expectation_may_be_written(self):
        path = self.decision("open")
        self.assertEqual(self.guard("Edit", file_path=path, old_string="Few", new_string="No"), 0)
        path = self.decision("decided", body="## Expected\n\n## Outcome\n")
        self.assertEqual(self.guard("Edit", file_path=path, old_string="## Expected\n", new_string="## Expected\nGrowth.\n"), 0)

    def test_a_decided_page_is_never_reopened(self):
        for status in ("decided", "reviewed"):
            path = self.decision(status)
            self.assertEqual(self.guard("Edit", file_path=path, old_string=f"status: {status}",
                                        new_string="status: open"), 2, status)
        path = self.decision("decided")
        self.assertEqual(self.guard("Edit", file_path=path, old_string="status: decided",
                                    new_string="status: reviewed\noutcome: better"), 0)

    def test_other_pages_are_ignored(self):
        path = self.write("cortex/concepts/a.md", page("concept", "## Expected\nx\n", status="decided"))
        self.assertEqual(self.guard("Edit", file_path=path, old_string="x", new_string="y"), 0)


if __name__ == "__main__":
    unittest.main()
