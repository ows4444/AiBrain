"""The log's one writer: `brain log` checks a line before it writes it, and refuses what would be lost. Run: brain test"""
import datetime
import json
import os
import subprocess
import sys

from support import ENGINE, TODAY, TempBrain, page, run_brain, vaultlib

import commands  # noqa: E402  (support puts engine/lib on the path)
import log  # noqa: E402

BIN = os.path.join(ENGINE, "bin", "brain")
HEADER = "---\ntitle: Log\ntype: log\n---\n\n# Log\n\nOne line per operation.\n"


class LogCommand(TempBrain):
    def setUp(self):
        super().setUp()
        self.write("cortex/concepts/spacing-effect.md", page(
            "concept", "Study spread over days lasts longer.\n", title="Spacing effect", aliases="[Spaced practice]",
            status="established", created="2026-01-01", updated="2026-01-01"))
        self.write("cortex/episodes/cepeda-2006.md", page(
            "episode", "A review of 254 studies.\n", title="Cepeda 2006", created="2026-01-01", updated="2026-01-01"))
        self.write("dormant/old-idea.md", page("concept", "Faded.\n", title="Old idea", status="emerging",
                                               created="2025-01-01", updated="2025-01-01"))
        self.path = self.write("hippocampus/log.md", HEADER)

    def text(self):
        with open(self.path, encoding="utf-8") as fh:
            return fh.read()

    def lines(self):
        return [line for line in self.text().splitlines() if line[:4].isdigit()]

    def brain_log(self, *args):
        env = {k: v for k, v in os.environ.items() if k != "BRAIN_ROOT"}
        return subprocess.run([sys.executable, BIN, "log", *args], capture_output=True, text=True, cwd=self.root,
                              env=env)

    def refused(self, *args, **kw):
        before = self.text()
        with self.assertRaises(log.Refused) as caught:
            log.write(self.root, *args, today=TODAY, **kw)
        self.assertEqual(self.text(), before)  # a refused line writes nothing
        return str(caught.exception)

    def test_a_recall_names_its_pages_by_file_name_whatever_name_they_were_given_by(self):
        out = log.write(self.root, "recall", "how long  between\nsessions", today=TODAY,
                      pages=["Spacing effect", "[[cepeda-2006]]", "spaced practice", "SPACING-EFFECT"])
        line = "2026-10-03 recall how long between sessions -> [[spacing-effect]], [[cepeda-2006]]"
        self.assertEqual(out, {"line": line, "pages": ["spacing-effect", "cepeda-2006"], "written": True})
        self.assertEqual(self.text(), HEADER + "\n" + line + "\n")  # apart from the prose above it
        log.write(self.root, "recall", "again", pages=["cepeda-2006"], today=TODAY)
        self.assertEqual(self.text().count("\n\n2026"), 1)  # the second line sits right under the first
        vault = vaultlib.Vault(self.root, today=TODAY)
        self.assertEqual(vault.recall_count[vault.resolve("cepeda-2006")], 2)
        self.assertEqual(len(vault.edge_weights()), 1)  # the two pages named together are now a pair

    def test_a_question_no_page_answered_is_still_a_line(self):
        self.assertEqual(log.write(self.root, "recall", "what is the capital of Australia", today=TODAY)["line"],
                         "2026-10-03 recall what is the capital of Australia -> none")
        event = vaultlib.read_events(self.root)[-1]
        self.assertEqual((event.op, event.arrow, event.targets), ("recall", True, []))

    def test_a_page_that_is_not_there_is_refused_with_the_closest_name(self):
        self.assertEqual(self.refused("recall", "q", ["spacing-efect"]),
                         "no page named 'spacing-efect' (closest: spacing-effect)")
        self.assertEqual(self.refused("recall", "q", ["spacing-effect", "zzz"]), "no page named 'zzz'")
        self.assertIn("no page named 'nope'", self.refused("review", "[[spacing-effect]]", result="see [[nope]]"))
        self.assertIn("no page named 'gone'", self.refused("explore", "[[gone]]", ["cepeda-2006"]))
        r = self.brain_log("recall", "q", "--pages", "spacing-efect")
        self.assertEqual((r.returncode, r.stdout), (1, ""))
        self.assertEqual(r.stderr, "brain log: no page named 'spacing-efect' (closest: spacing-effect); "
                                   "nothing was written\n")
        self.assertEqual(self.lines(), [])

    def test_a_dormant_page_and_links_typed_in_the_line_are_accepted(self):
        self.assertEqual(log.write(self.root, "recall", "what faded", ["Old idea"], today=TODAY)["line"],
                         "2026-10-03 recall what faded -> [[Old idea]]")
        self.assertEqual(log.write(self.root, "review", "[[spacing-effect]]", result="worse,  2 lessons",
                                 today=TODAY)["line"], "2026-10-03 review [[spacing-effect]] -> worse, 2 lessons")
        self.assertEqual(log.write(self.root, "decide", "weekly review", ["cepeda-2006"], "review 2027-01-09",
                                 today=TODAY)["line"],
                         "2026-10-03 decide weekly review -> [[cepeda-2006]], review 2027-01-09")

    def test_an_unknown_operation_is_refused(self):
        self.assertIn("'recal' is not an operation of the log; one of: ingest, recall,", self.refused("recal", "q"))

    def test_a_rehearsal_line_needs_its_pages(self):
        for op, what in (("recall", "rehearse"), ("recall", "rehearse fully"), ("rehearse", "missed")):
            self.assertEqual(self.refused(op, what), "a rehearsal line names the pages rehearsed: give --pages")
        log.write(self.root, "recall", "rehearse fully", ["spacing-effect"], today=TODAY)
        log.write(self.root, "rehearse", "missed", ["spacing-effect"], today=TODAY)
        self.assertEqual(self.lines(), ["2026-10-03 recall rehearse fully -> [[spacing-effect]]",
                                        "2026-10-03 rehearse missed -> [[spacing-effect]]"])
        vault = vaultlib.Vault(self.root, today=TODAY)
        # In the order they happened: recalled first, then missed on the same day.
        self.assertEqual(vault.rehearsals[vault.resolve("spacing-effect")], [(TODAY, True), (TODAY, False)])

    def test_a_rehearsal_the_owner_passed_says_how_well(self):
        # Pass or miss was all a line said, so nothing told a page recalled whole from one recalled with a
        # gap: the intervals are to be fitted to that (TASKS 31), and a grade never written cannot be read later.
        said = ("a recall line that starts with `rehearse` is a rehearsal the owner passed, and says how well and "
                "no more: `recall rehearse fully` or `recall rehearse partly`")
        for what in ("rehearse", "rehearse well", "rehearse fully and then some", "rehearse schedule for the exam?"):
            self.assertEqual(self.refused("recall", what, ["spacing-effect"]), said, what)
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write("\n2026-09-20 recall rehearse -> [[spacing-effect]]\n")  # a line from before answers were graded
        for op, what in (("recall", "rehearse partly"), ("recall", "rehearse fully"), ("rehearse", "missed")):
            log.write(self.root, op, what, ["spacing-effect"], today=TODAY)
        self.assertEqual(self.lines()[1:], ["2026-10-03 recall rehearse partly -> [[spacing-effect]]",
                                            "2026-10-03 recall rehearse fully -> [[spacing-effect]]",
                                            "2026-10-03 rehearse missed -> [[spacing-effect]]"])
        vault, before = vaultlib.Vault(self.root, today=TODAY), datetime.date(2026, 9, 20)
        spacing = vault.resolve("spacing-effect")
        self.assertEqual(vault.rehearsal_grades[spacing],
                         [(before, None), (TODAY, "partly"), (TODAY, "fully"), (TODAY, "missed")])
        # The schedule reads pass or miss, as it did: a page recalled partly is pushed out as one recalled
        # fully is (the second pass of the day earns nothing, its interval has not passed), a miss starts it over.
        self.assertEqual(vault.rehearsals[spacing], [(before, True), (TODAY, True), (TODAY, True), (TODAY, False)])
        self.assertEqual([vault.as_of(n).strength(spacing) for n in (1, 2, 3, 4)], [1, 2, 2, 0])
        self.assertEqual(vault.as_of(2).rehearsal_grades[spacing], [(before, None), (TODAY, "partly")])
        told = subprocess.run([sys.executable, BIN, "since", "2026-09-20", "--until", "2026-10-03"], capture_output=True,
                              text=True, cwd=self.root, env={k: v for k, v in os.environ.items() if k != "BRAIN_ROOT"})
        self.assertIn("\nrehearsals  3 passed (1 fully, 1 partly), 1 missed\n", told.stdout)

    def test_the_question_is_one_line_without_an_arrow_and_cut_at_120_characters(self):
        long = "why " + "x" * 200
        line = log.write(self.root, "recall", long + " -> still part of it", ["cepeda-2006"], today=TODAY)["line"]
        self.assertEqual(line, "2026-10-03 recall why " + "x" * 116 + " -> [[cepeda-2006]]")
        kept = log.write(self.root, "sleep", "a -> b " + "y" * 200, result="1 concept", today=TODAY)["line"]
        self.assertEqual(kept, "2026-10-03 sleep a → b " + "y" * 200 + " -> 1 concept")  # only a question is cut
        self.assertEqual(vaultlib.read_events(self.root)[-1].what, "a → b " + "y" * 200)

    def test_a_line_with_nothing_before_the_arrow(self):
        self.assertEqual(log.write(self.root, "owner", result="OWNER.md filled", today=TODAY)["line"],
                         "2026-10-03 owner -> OWNER.md filled")
        event = vaultlib.read_events(self.root)[-1]
        self.assertEqual((event.op, event.what, event.rest), ("owner", "", "-> OWNER.md filled"))

    def test_a_credential_is_refused_and_not_repeated(self):
        key = "AKIA" + "ABCDEFGHIJKLMNOP"
        why = self.refused("recall", f"is {key} still valid")
        self.assertEqual(why, "the line holds a possible credential (AWS access key), which is not repeated here")

    def test_a_dry_run_writes_nothing_and_json_gives_the_line(self):
        r = self.brain_log("recall", "what", "is", "it", "--pages", "cepeda-2006", "--dry-run")
        now = rf"{datetime.date.today().isoformat()} \d\d:\d\d"  # the day and the time of day it was written at
        self.assertEqual(r.returncode, 0)
        self.assertRegex(r.stdout, rf"^would log: {now} recall what is it -> \[\[cepeda-2006\]\]\n$")
        self.assertEqual(self.lines(), [])
        r = self.brain_log("ingest", "senses/a.md", "--result", "1 episode", "--json")
        written = json.loads(r.stdout)
        self.assertRegex(written["line"], rf"^{now} ingest senses/a.md -> 1 episode$")
        self.assertEqual((written["pages"], written["written"]), ([], True))
        r = self.brain_log("recall", "rehearse", "fully", "--pages", "spacing-effect")
        self.assertRegex(r.stdout, rf"^logged: {now} recall rehearse fully -> \[\[spacing-effect\]\]\n$")
        self.assertEqual(len(self.lines()), 2)

    def test_a_missing_empty_or_unfinished_log_is_put_right_first(self):
        os.remove(self.path)
        log.write(self.root, "sleep", "1 episode", result="none", today=TODAY)
        self.assertEqual(self.text(), log.HEADER + "2026-10-03 sleep 1 episode -> none\n")
        self.assertEqual(vaultlib.Vault(self.root, today=TODAY).of_type("log")[0].rel, "hippocampus/log.md")
        self.write("hippocampus/log.md", " \n")
        log.write(self.root, "sleep", "2 episodes", result="none", today=TODAY)
        self.assertEqual(self.text(), log.HEADER + "2026-10-03 sleep 2 episodes -> none\n")
        self.write("hippocampus/log.md", HEADER + "\n2026-10-01 sleep 0 episodes -> none")  # no newline at its end
        log.write(self.root, "sleep", "3 episodes", result="none", today=TODAY)
        self.assertEqual(self.lines(), ["2026-10-01 sleep 0 episodes -> none", "2026-10-03 sleep 3 episodes -> none"])
        self.assertNotIn("none\n\n2026-10-03", self.text())

    def test_outside_a_brain_it_writes_nothing(self):
        with self.assertRaises(commands.Refused) as stopped:
            commands.call("log", ["recall", "q"], root=os.path.join(self.root, "cortex"))
        self.assertIn("not a brain", str(stopped.exception))


class TimeOfDay(TempBrain):
    """A line carries the time it was written at; two of one day are then in order, and older lines still read."""

    def setUp(self):
        super().setUp()
        self.write("cortex/concepts/a.md", page("concept", "A page.\n", title="A", status="established",
                                                created="2026-01-01", updated="2026-01-01"))

    def test_the_command_writes_the_time_and_a_line_dated_from_outside_has_one_only_when_given(self):
        self.write("hippocampus/log.md", HEADER)
        self.assertEqual(log.write(self.root, "sleep", "1 episode", today=TODAY, clock="07:30")["line"],
                         "2026-10-03 07:30 sleep 1 episode -> none")
        self.assertEqual(log.write(self.root, "sleep", "2 episodes", today=TODAY)["line"], "2026-10-03 sleep 2 episodes -> none")
        written = log.write(self.root, "recall", "what is a", ["a"])["line"]
        self.assertRegex(written, rf"^{datetime.date.today().isoformat()} \d\d:\d\d recall what is a -> \[\[a\]\]$")
        events = vaultlib.read_events(self.root)
        self.assertEqual([(e.date, e.time, e.op) for e in events[:2]],
                         [("2026-10-03", "", "sleep"), ("2026-10-03", "07:30", "sleep")])  # no time: before the timed
        self.assertEqual((events[2].op, events[2].targets, vaultlib.as_written(events[2])), ("recall", ["a"], written))

    def test_two_operations_of_one_day_are_in_the_order_of_their_times_whatever_the_file_s(self):
        self.log("2026-10-02 18:00 rehearse missed -> [[a]]",   # written late, as a log merged from two copies is
                 "2026-10-01 14:05 recall the second question -> [[a]]",
                 "2026-10-01 09:10 recall the first question -> [[a]]",
                 "2026-10-01 recall asked before the time was written -> [[a]]",
                 "2026-10-02 08:00 recall rehearse -> [[a]]",
                 "2026-09-30 23:59 sleep 1 episode -> none")
        vault = vaultlib.Vault(self.root, today=TODAY)
        self.assertEqual([vaultlib.as_written(e) for e in vault.events], [
            "2026-09-30 23:59 sleep 1 episode -> none",
            "2026-10-01 recall asked before the time was written -> [[a]]",
            "2026-10-01 09:10 recall the first question -> [[a]]",
            "2026-10-01 14:05 recall the second question -> [[a]]",
            "2026-10-02 08:00 recall rehearse -> [[a]]",
            "2026-10-02 18:00 rehearse missed -> [[a]]"])
        day = datetime.date(2026, 10, 2)
        self.assertEqual(vault.rehearsals[vault.resolve("a")], [(day, True), (day, False)])  # recalled, then missed
        since = commands.call("since", ["2026-10-01", "--until", "2026-10-01"], root=self.root)
        self.assertEqual(since["questions"], ["2026-10-01 asked before the time was written", "2026-10-01 the first question",
                                              "2026-10-01 the second question"])
        self.assertEqual(vault.as_of(3).recall_count, {vault.resolve("a"): 2})  # the brain as it was at 14:05

    def test_the_briefing_shows_a_timed_line_and_still_skips_recalls(self):
        self.log("2026-10-01 09:10 recall a question -> [[a]]", "2026-10-01 10:00 sleep 1 episode -> none")
        briefing = self.run_hook("wake_up.py", {}).stdout
        self.assertIn("Last activity:\n  2026-10-01 10:00 sleep 1 episode -> none\n", briefing)
        self.assertNotIn("a question", briefing)

    def test_a_time_that_is_none_is_not_read_as_one(self):
        self.log("2026-10-01 25:99 recall at no such time -> [[a]]", "2026-10-01 9:05 recall nor this -> [[a]]",
                 "2026-10-01 23:59 recall the last minute -> [[a]]", "2026-10-01 tidy things -> done")
        vault = vaultlib.Vault(self.root, today=TODAY)
        self.assertEqual([(e.time, e.op) for e in vault.events], [("", "25:99"), ("", "9:05"), ("", "tidy"), ("23:59", "recall")])
        self.assertEqual(vault.recall_count, {vault.resolve("a"): 1})
        # What it could not read as a time is an operation it does not know: listed, with the line as it was written.
        self.assertEqual(vault.log_problems(), ["2026-10-01 25:99 recall at no such time -> [[a]]",
                                                "2026-10-01 9:05 recall nor this -> [[a]]", "2026-10-01 tidy things -> done"])


class LogCheck(TempBrain):
    """`brain check` lists what the log holds and nothing reads: the lines `brain log` would have refused."""

    def check(self, *args):
        r = subprocess.run([sys.executable, BIN, "check", *args], capture_output=True, text=True, cwd=self.root,
                           env={k: v for k, v in os.environ.items() if k != "BRAIN_ROOT"})
        return r.returncode, r.stdout

    def test_lines_read_as_nothing_and_names_that_reach_no_page_are_listed_and_do_not_fail(self):
        self.write("cortex/concepts/spacing-effect.md", page(
            "concept", "Study spread over days lasts longer.\n", title="Spacing effect", status="established",
            created="2026-01-01", updated="2026-01-01"))
        self.write("dormant/old-idea.md", page("concept", "Faded.\n", title="Old idea", status="emerging",
                                               created="2025-01-01", updated="2025-01-01"))
        self.log("2026-10-01 recall fine -> [[spacing-effect]], [[Old idea]]",
                 "2026-10-02 recall typo test -> [[spacing-efect]], [[no-such-page]], [[spacing-effect]]",
                 "2026-10-02 rehearse missed -> [[gone]]",
                 "2026-10-02 sleep 2 episodes -> [[not-a-recall]]",
                 "2026-10-02 recall no arrow at all",
                 "2026-10-2 recall bad date -> [[spacing-effect]]",
                 "2026-02-30 recall a date that does not exist -> [[spacing-effect]]",
                 "2026-10-03 sleep",
                 "Notes in prose are not log lines, even with 2026-10-03 in them.")
        code, out = self.check("--json")
        report = json.loads(out)
        self.assertEqual(code, 0)  # history may name pages since merged: listed, never failed
        self.assertEqual(report["log_unread"], ["2026-10-2 recall bad date -> [[spacing-effect]]",
                                                "2026-02-30 recall a date that does not exist -> [[spacing-effect]]",
                                                "2026-10-03 sleep"])
        self.assertEqual(report["log_unresolved"], [
            {"line": "2026-10-02 recall typo test -> [[spacing-efect]], [[no-such-page]], [[spacing-effect]]",
             "names": ["spacing-efect", "no-such-page"]},
            {"line": "2026-10-02 rehearse missed -> [[gone]]", "names": ["gone"]}])
        code, text = self.check()
        self.assertEqual(code, 0)
        self.assertIn("log lines read as nothing (they do not parse, or their date does not exist): 3\n"
                      "  2026-10-2 recall bad date -> [[spacing-effect]]\n", text)
        self.assertIn("recall lines naming a page that is not here (it strengthens nothing): 2\n", text)
        self.assertIn("  2026-10-02 rehearse missed -> [[gone]]  (not a page: gone)\n", text)

    def test_a_brain_with_no_log_has_nothing_to_list(self):
        report = json.loads(self.check("--json")[1])
        self.assertEqual((report["log_unread"], report["log_unresolved"]), ([], []))


class Verdicts(TempBrain):
    """The critic's verdict on a run is a line of the log, so a failed run is still waiting at the next session."""

    RUN = "2026-10-01 09:12 ingest senses/a.md"

    def setUp(self):
        super().setUp()
        self.log(f"{self.RUN} -> 1 episode, 2 candidates", "2026-10-01 sleep 3 episodes -> 1 concept")

    def critic(self, run, *result):
        return commands.call("log", ["critic", run, *(["--result", *result] if result else [])], root=self.root)

    def waiting(self):
        return commands.call("tend", ["--check"], root=self.root)["judged"]

    def test_a_verdict_names_a_run_the_log_holds_and_says_pass_or_how_many_defects(self):
        written = self.critic(self.RUN, "fail: 2 defects")
        self.assertRegex(written["line"], rf"^\d{{4}}-\d\d-\d\d \d\d:\d\d critic {self.RUN} -> fail: 2 defects$")
        self.critic("2026-10-01 sleep 3 episodes", "pass")  # a line written with no time of day is named without one
        self.critic(self.RUN, "fail: 1 defect")
        for run, result, why in (
                (self.RUN, ["fail"], "--result \"fail: <n> defects\""),
                (self.RUN, ["fail: 0 defects"], "--result \"pass\""),
                (self.RUN, ["passed"], "--result \"pass\""),
                (self.RUN, [], "--result \"pass\""),
                ("2026-10-01 ingest senses/a.md", ["pass"], "no line of the log is the run"),  # its time left out
                ("the last run", ["pass"], "no line of the log is the run"),
                (written["line"].split(" -> ")[0], ["pass"], "no line of the log is the run")):  # a verdict is no run
            with self.assertRaises(commands.Refused) as refused:
                self.critic(run, *result)
            self.assertIn(why, str(refused.exception), (run, result))
        with self.assertRaises(commands.Refused):
            commands.call("log", ["critic", self.RUN, "--result", "pass", "--pages", "a"], root=self.root)

    def test_a_fail_waits_until_a_pass_or_a_rollback_closes_it(self):
        self.critic(self.RUN, "fail: 2 defects")
        self.assertEqual([(r["run"], r["verdict"]) for r in self.waiting()], [(self.RUN, "fail: 2 defects")])
        r = subprocess.run([sys.executable, os.path.join(ENGINE, "bin", "brain"), "tend", "--check"], text=True,
                           capture_output=True, env=dict(os.environ, BRAIN_ROOT=self.root))
        self.assertIn(f"runs judged fail  1: {self.RUN} (fail: 2 defects)  (fix the critic's defects and judge again, "
                      "or /rollback)", r.stdout)
        self.critic(self.RUN, "pass")                                     # fixed, and judged again
        self.assertEqual(self.waiting(), [])
        self.critic(self.RUN, "fail: 1 defect")                           # judged once more, and failed
        self.assertEqual(len(self.waiting()), 1)
        commands.call("log", ["rollback", self.RUN, "--result", "2 files restored"], root=self.root)
        self.assertEqual(self.waiting(), [])                              # undone: nothing of it is left to fix


class Ratings(TempBrain):
    """S3: an answer the owner judged is logged with the pages that hold it, and its question joins their own set."""

    QUESTION = "how far apart should study sessions be"

    def setUp(self):
        super().setUp()
        self.write("cortex/concepts/spacing-effect.md", page(
            "concept", "Study spread over days lasts longer than study crammed into one sitting.\n",
            title="Spacing effect", status="established", created="2026-01-01", updated="2026-01-01"))
        self.write("cortex/episodes/cepeda-2006.md", page(
            "episode", "A review of 254 studies of how far apart sessions should be.\n", title="Cepeda 2006",
            created="2026-01-01", updated="2026-01-01"))
        self.log = self.write("hippocampus/log.md", HEADER)
        self.set = os.path.join(self.root, "motor", "eval-questions.json")

    def questions(self):
        with open(self.set, encoding="utf-8") as fh:
            return json.load(fh)["questions"]

    def test_a_bad_answer_becomes_a_question_eval_then_asks(self):
        out = log.write(self.root, "rate", f"bad {self.QUESTION}", pages=["Spacing effect", "cepeda-2006"],
                        today=TODAY)
        self.assertEqual(out["line"], f"2026-10-03 rate bad {self.QUESTION} -> [[spacing-effect]], [[cepeda-2006]]")
        self.assertEqual(out["question"], {"path": os.path.join("motor", "eval-questions.json"), "id": "r01",
                                           "added": True})
        self.assertEqual(self.questions(), [{"id": "r01", "question": self.QUESTION,
                                             "expect": ["spacing-effect", "cepeda-2006"], "rated": "bad",
                                             "date": "2026-10-03"}])
        vault = vaultlib.Vault(self.root, today=TODAY)
        self.assertNotIn(vault.resolve("spacing-effect"), vault.recall_count)  # a rating strengthens nothing
        run = run_brain(None, "eval", "--root", self.root, "--questions", self.set, "--json")
        self.assertEqual(run.returncode, 0, run.stderr)
        result = json.loads(run.stdout)
        self.assertEqual([r["id"] for r in result["retrieval"]["per_question"]["recall"]], ["r01"])
        self.assertEqual(result["problems"], [])
        self.assertEqual(run_brain(self.root, "check", "--json").returncode, 0)  # the set it wrote checks clean

    def test_a_missing_answer_joins_a_set_the_owner_wrote_under_the_next_free_id(self):
        os.makedirs(os.path.dirname(self.set))
        with open(self.set, "w", encoding="utf-8") as fh:
            json.dump({"about": "mine", "questions": [{"id": "r01", "question": "what lasts", "expect": ["cepeda-2006"]},
                                                      "not a question"]}, fh)
        run = run_brain(self.root, "log", "rate", "missing", "What does Cepeda say?", "--pages", "cepeda-2006",
                        today=TODAY)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("added it to your question set as r02 (motor/eval-questions.json): `brain eval --root . "
                      "--questions motor/eval-questions.json` asks it from now on", run.stdout)
        self.assertEqual([q["id"] for q in self.questions()[::2]], ["r01", "r02"])
        self.assertEqual(self.questions()[2]["rated"], "missing")
        with open(self.set, encoding="utf-8") as fh:
            self.assertEqual(json.load(fh)["about"], "mine")  # the owner's own words stay
        # The same question in other spacing and case keeps its place: it is logged, and not added twice.
        run = run_brain(self.root, "log", "rate", "bad", "what  does cepeda say?", "--pages", "spacing-effect")
        self.assertIn("the question is in your question set already, as r02", run.stdout)
        self.assertEqual(len(self.questions()), 3)
        self.assertEqual(self.questions()[2]["expect"], ["cepeda-2006"])
        with open(self.log, encoding="utf-8") as fh:
            self.assertEqual(sum(1 for line in fh if " rate " in line), 2)

    def test_a_dry_run_says_what_it_would_add_and_writes_nothing(self):
        run = run_brain(self.root, "log", "rate", "bad", self.QUESTION, "--pages", "spacing-effect", "--dry-run")
        self.assertIn("would add it to your question set as r01", run.stdout)
        self.assertFalse(os.path.exists(self.set))
        with open(self.log, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), HEADER)
        run = run_brain(self.root, "log", "rate", "bad", self.QUESTION, "--pages", "spacing-effect", "--json")
        self.assertEqual(json.loads(run.stdout)["question"]["id"], "r01")

    def test_a_rating_that_breaks_a_rule_writes_nothing(self):
        for what, pages, why in (
                ("fine " + self.QUESTION, ["spacing-effect"], 'a rate line says how the answer was'),
                ("bad", ["spacing-effect"], 'a rate line says how the answer was'),
                ("bad " + self.QUESTION, [], "a question no page answers is a gap"),
                ("bad " + self.QUESTION, ["spacing"], "no page named 'spacing'")):
            with self.assertRaises(log.Refused) as caught:
                log.write(self.root, "rate", what, pages=pages, today=TODAY)
            self.assertIn(why, str(caught.exception), what)
        os.makedirs(os.path.dirname(self.set))
        for broken in ("{not json", '{"questions": {}}', "[]"):
            with open(self.set, "w", encoding="utf-8") as fh:
                fh.write(broken)
            with self.assertRaises(log.Refused) as caught:
                log.write(self.root, "rate", "bad " + self.QUESTION, pages=["spacing-effect"], today=TODAY)
            self.assertIn("cannot be read as a question set", str(caught.exception), broken)
        with open(self.log, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), HEADER)

    def test_a_long_question_is_cut_in_the_log_and_kept_whole_in_the_set(self):
        long = "why " + "and why " * 30 + "does spacing help"
        out = log.write(self.root, "rate", "missing " + long, pages=["spacing-effect"], today=TODAY)
        self.assertLess(len(out["line"].split(" -> ")[0]), len(long))
        self.assertEqual(self.questions()[0]["question"], " ".join(long.split()))
