"""`brain usage`: whether Claude checks the brain, cites it and keeps out of its own memory, read from transcripts
made up here in the shape tests/fixtures/session.jsonl pins. Run: brain test"""
import datetime
import json
import os
import re
import sys
import time
from unittest import mock

from support import HOOKS, TempBrain, page

sys.path.insert(0, HOOKS)
import check_recall  # noqa: E402
import commands  # noqa: E402
import session  # noqa: E402
import usage  # noqa: E402

DAY, LATE = "2026-10-02T09:00:00.000Z", "2026-08-01T09:00:00.000Z"


def said(text, when=DAY, **more):
    return {"type": "user", "timestamp": when, "message": {"role": "user", "content": text}, **more}


def did(*parts):
    return {"type": "assistant", "message": {"role": "assistant", "content": list(parts)}}


def call(name, **args):
    return {"type": "tool_use", "id": name, "name": name, "input": args}


def words(text):
    return {"type": "text", "text": text}


class Usage(TempBrain):
    def setUp(self):
        super().setUp()
        self.home = os.path.join(self.root, ".claude-home")
        self.project = re.sub(r"[^A-Za-z0-9]", "-", os.path.expanduser("~")) + "-work-tea"
        memory = os.path.join(self.home, "projects", self.project, "memory")
        self.transcript("one", [
            did(words("before any prompt: no turn to count it in")),
            said("what do my notes say about steeping?"),
            did(words("Let me look."), call("Bash", command="brain recall steeping")),
            {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "Bash", "content": "x"}]}},
            did(words("See [[steeping]], and "), words("cortex/concepts/steeping.md.")),
            said("tidy my notes", isSidechain=True),
            did(words("an agent's own words"), call("Bash", command="brain search tea")) | {"isSidechain": True},
            said("tidy the list"),
            did(words("Noted."), call("Write", file_path=os.path.join(memory, "tea.md")), "not a block"),
            said("which teas did I try?"),
            did(call("mcp__plugin_aibrain_brain__search"), words("Oolong and green.")),
            said("is it late?", when=LATE),
            did({"type": "thinking", "thinking": "neither a call nor words"}),
            {"type": "assistant", "message": {"role": "assistant", "content": "Out of the period."}},
        ], broken=True)
        self.transcript("two", [said("how old is this?", when=LATE), did(words("Old."))])
        self.write(os.path.join(memory, "tea.md"), "a note\n")
        self.write(os.path.join(memory, "old.md"), "an old note\n")
        self.write(os.path.join(memory, "MEMORY.md"), "- [Tea](tea.md)\n")
        old = time.mktime(datetime.date(2026, 1, 1).timetuple())
        os.utime(os.path.join(memory, "old.md"), (old, old))
        new = time.mktime(datetime.date(2026, 10, 2).timetuple())
        os.utime(os.path.join(memory, "tea.md"), (new, new))
        os.makedirs(os.path.join(self.home, "projects", "unreadable", "gone.jsonl"))  # a folder: open() fails
        self.write(".cache/prompt-recall.log", "2026-10-02 10:00 312 match (0.80) | what do my notes say\n"
                                               "2026-10-02 10:05 0 short | ok\n"
                                               "2026-08-01 10:00 120 match (0.70) | out of the period\n"
                                               "not a line of the log\n")
        self.write("cortex/episodes/tea-notes.md", page("episode", "Notes on tea.\n", title="Tea notes",
                                                        created="2026-10-01", updated="2026-10-01"))
        self.log("2026-10-01 recall what about steeping -> none", "2026-08-01 recall old -> none")

    def transcript(self, name, entries, broken=False):
        lines = [json.dumps(e) for e in entries] + (["{not json"] if broken else [])
        self.write(os.path.join(self.home, "projects", self.project, name + ".jsonl"), "\n".join(lines) + "\n")

    def usage(self, *args):
        return commands.call("usage", ["--config", self.home, *args], root=self.root)


class WhatItCounts(Usage):
    def test_each_number_from_the_transcripts_the_log_and_the_memory(self):
        r = self.usage("--since", "2026-09-01", "--until", "2026-10-03")
        self.assertEqual(r["all"], {"sessions": 1, "read_brain": 1, "wrote_memory": 1, "prompts": 3, "questions": 2,
                                    "checked": 2, "answers": 2, "cited": 1})
        self.assertEqual(r["projects"], {self.project: r["all"]})  # the session of the old turns is not counted
        self.assertEqual(r["memory"], {"total": 2, "changed": 1})
        self.assertEqual((r["recalls"], r["not_covered"]), (1, 2))  # a gap stays open whenever it was asked
        self.assertEqual(r["prompt_recall"], {"judged": 2, "given": 1})
        self.assertEqual(r["growth"], {"pages": 1, "episodes": 1})
        self.assertEqual(r["unread"], [os.path.join(self.home, "projects", "unreadable", "gone.jsonl")])

    def test_a_month_runs_to_its_end_and_no_from_means_the_last_seven_days(self):
        r = self.usage("--since", "2026-10")
        self.assertEqual((r["from"], r["until"], r["all"]["sessions"]), ("2026-10-01", "2026-10-31", 1))
        with mock.patch.dict(os.environ, {"BRAIN_TODAY": "2026-10-03"}):
            r = self.usage()
        self.assertEqual((r["from"], r["until"], r["all"]["prompts"]), ("2026-09-26", "2026-10-03", 3))
        with mock.patch.dict(os.environ, {"BRAIN_TODAY": "2026-10-03"}):
            r = self.usage("--since", "2026-10-01")
        self.assertEqual(r["until"], "2026-10-03")

    def test_a_date_it_cannot_read_is_refused(self):
        with self.assertRaisesRegex(commands.Refused, "not a date or a month: last-week"):
            self.usage("--since", "last-week")

    def test_the_config_folder_is_claude_code_s_own_unless_named(self):
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": self.home}):
            self.assertEqual(session.config_home(), self.home)
            self.assertEqual(commands.call("usage", [], root=self.root)["config"], self.home)
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ""}):
            self.assertEqual(session.config_home(), os.path.join(os.path.expanduser("~"), ".claude"))

    def test_it_reads_the_brain_as_the_stop_hook_does(self):
        # A wall never imports the library, so the two patterns are copies: held equal here.
        self.assertEqual((usage.BRAIN_READ.pattern, usage.MCP_READ.pattern),
                         (check_recall.BRAIN_READ.pattern, check_recall.MCP_READ.pattern))


class WhatItSays(Usage):
    def test_the_text_gives_each_share_and_each_project_by_its_short_name(self):
        text = usage.render(self.usage("--since", "2026-09-01", "--until", "2026-10-03"), None)
        self.assertIn("sessions     1: read the brain in 1 of 1 (100%), wrote Claude Code memory in 1 of 1 (100%)", text)
        self.assertIn("checked      2 of 2 (100%) questions ran recall or search first", text)
        self.assertIn("cited        1 of 2 (50%) answers named a page", text)
        self.assertIn("recall lines in the log, 1.0 a session", text)
        self.assertIn("\n  work-tea  1, 2/2, 1/2", text)
        self.assertIn("unread: ", text)

    def test_a_period_with_no_session_says_so_without_dividing_by_nothing(self):
        r = self.usage("--since", "2025-01-01", "--until", "2025-01-02")
        r["projects"]["elsewhere"] = dict(r["all"], sessions=1)  # a project named not after the home folder
        text = usage.render(r, None)
        self.assertIn("checked      0 of 0 questions", text)
        self.assertIn("recalls      0 recall lines in the log\n", text)
        self.assertIn("\n  elsewhere  1, 0/0, 0/0", text)
        empty = commands.call("usage", ["--config", os.path.join(self.root, "nothing")], root=self.root)
        self.assertNotIn("by project", usage.render(empty, None))
        self.assertNotIn("unread", usage.render(empty, None))
