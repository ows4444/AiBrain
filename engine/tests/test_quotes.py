"""brain quotes: every quotation on an episode is in its input, word for word, where it says it is. Run: brain test"""
import json
import os
import subprocess
import sys
from unittest import mock

from support import HOOKS, TempBrain, page, run_brain

import quotes  # noqa: E402  (support puts engine/lib on the path)

TALK = """# A talk on spacing

[00:10] Welcome. Today I want to talk about spacing.
[01:30] The gap that works best grows with the delay before the test,
and that is not something most students believe.
[03:00] I would never tell you to cram. Don't cram the night before.
"""


def episode(body, **fields):
    fields = dict(dict(title="Talk", summary="A talk.", created="2026-01-01", updated="2026-01-01",
                       input="senses/talk.md"), **fields)
    return page("episode", "\n# Talk\n\n" + body, **fields)


class Quotes(TempBrain):
    def setUp(self):
        super().setUp()
        self.write("senses/talk.md", TALK)

    def quotes(self, *args):
        r = run_brain(self.root, "quotes", "--json", *args)
        return r.returncode, json.loads(r.stdout) if r.stdout.strip() else r.stderr

    def listed(self, *args):
        return [(p["line"], p["kind"]) for p in self.quotes(*args)[1]["problems"]]

    def test_a_quotation_is_found_word_for_word_where_it_says(self):
        self.write("cortex/episodes/talk.md", episode("\n".join([
            '- "The gap that works best grows with the delay" (01:30), the speaker says.',  # 12
            '- Across a line: "grows with the',                                             # 13
            '  delay before the test" (1:30).',
            '- Anywhere, with no position: "I would never tell you to cram."',              # 15
            '- Curly marks, any case: “DON’T CRAM THE NIGHT” (03:00).',                     # 16
            '- A typed link is no position: "Don\'t cram the night" (contradicts:: [[x]]).',
            '- Too short to be a quotation: "spacing works".',
            '- In code it is no quotation: `"not in the talk at all"`.'])))
        self.assertEqual(self.quotes(), (0, {"checked": {"episodes": 1, "quotes": 5, "positions": 3},
                                             "problems": [], "skipped": [], "cuts": []}))
        self.assertIn("5 quotations on 1 episode (3 at a position checked), each in its input word for word",
                      run_brain(self.root, "quotes").stdout)

    def test_what_is_not_there_not_there_or_cut_to_say_the_opposite_is_listed(self):
        self.write("cortex/episodes/talk.md", episode("\n".join([
            '"I would never tell you to cram" (00:10)',                  # 12: elsewhere
            '',
            '"spacing doubles retention every time" (01:30)',            # 14: missing
            '',
            '"the best gap grows with the delay" (01:30)',               # 16: tidied, so missing
            '',
            '"that is ... something most students believe" (01:30)',    # 18: the cut drops "not"
            '',
            '"Welcome ... talk about spacing" (00:10)',                  # 20: a piece of one word
            '',
            '"Welcome. Today I want ... talk about spacing" (00:10)'])))  # 22: a fair cut
        code, result = self.quotes("--show-cuts")
        self.assertEqual(code, 1)
        self.assertEqual([(p["line"], p["kind"], p["why"]) for p in result["problems"]], [
            (12, "elsewhere", "in senses/talk.md, but not at 00:10"),
            (14, "missing", "not in senses/talk.md"),
            (16, "missing", "not in senses/talk.md"),
            (18, "cut", "the cut leaves out 'not', which stood between its pieces"),
            (20, "cut", "a piece of the cut is under two words, which proves nothing")])
        self.assertEqual([(c["line"], c["left_out"]) for c in result["cuts"]], [(18, ["not"]), (22, ["to"])])
        text = run_brain(self.root, "quotes").stdout
        self.assertIn('cortex/episodes/talk.md:14: missing "spacing doubles retention every time": not in senses/talk.md',
                      text)
        self.assertNotIn("leaves out: to", text)  # cuts are listed only when asked for

    def test_a_document_is_checked_by_page_lines_or_form_feeds(self):
        self.write("senses/doc.md", "Page 1\nIntro text here.\nPage 2\nA review of 254 studies found the same.\n")
        self.write("senses/pdf.md", "Intro text here.\n\fA review of 254 studies found the same.\n")
        for name in ("doc", "pdf"):
            self.write(f"cortex/episodes/{name}.md", episode(
                '"a review of 254 studies" (page 2), "a review of 254 studies" (pp. 1-2) and "a review of 254 '
                'studies" (p. 1).\n', title=name, input=f"senses/{name}.md"))
        self.assertEqual(self.listed(), [(12, "elsewhere"), (12, "elsewhere")])

    def test_any_script_is_compared_letter_by_letter(self):
        self.write("senses/urdu.md", "یادداشت کا اثر وقت کے ساتھ بڑھتا ہے۔\n")
        self.write("senses/chinese.md", "间隔学习的效果随着时间而增长。\n")
        self.write("cortex/episodes/urdu.md", episode('"یادداشت کا اثر وقت" اور "یادداشت کا اثر کم" ہے۔\n',
                                                       title="Urdu", input="senses/urdu.md"))
        self.write("cortex/episodes/chinese.md", episode("“间隔学习的效果” 和 “间隔学习没有效果”。\n",
                                                          title="Chinese", input="senses/chinese.md"))
        code, result = self.quotes()
        self.assertEqual([(p["page"], p["kind"]) for p in result["problems"]],
                         [("cortex/episodes/chinese.md", "missing"), ("cortex/episodes/urdu.md", "missing")])
        self.assertEqual(result["checked"]["quotes"], 4)
        self.assertEqual(quotes.words("Don’t  STOP, cafe\u0301!"), "dont stop café")  # é typed two ways is one é

    def test_an_input_that_is_gone_or_no_text_is_said_and_some_episodes_are_not_read(self):
        self.write("cortex/episodes/gone.md", episode('"words from a lost file"\n', title="Gone", input="senses/gone.md"))
        with open(os.path.join(self.root, "senses", "scan.pdf"), "wb") as fh:
            fh.write(b"%PDF-1.4\0binary")
        self.write("cortex/episodes/scan.md", episode('"words from a scan"\n', title="Scan", input="senses/scan.pdf"))
        self.write("cortex/episodes/own.md", episode('"my own words here"\n', title="Own", input=""))
        self.write("cortex/episodes/idea.md", episode('"an idea pushed further"\n', title="Idea", origin="generated",
                                                      input=""))
        code, result = self.quotes()
        self.assertEqual(code, 1)
        self.assertEqual([(p["page"], p["kind"], p["why"]) for p in result["problems"]], [
            ("cortex/episodes/gone.md", "input", "its input senses/gone.md is not there"),
            ("cortex/episodes/scan.md", "input", "its input senses/scan.pdf holds no text")])
        self.assertEqual([s["page"] for s in result["skipped"]], ["cortex/episodes/own.md"])

    def test_an_input_too_large_or_unreadable_holds_no_text_and_a_mark_of_another_kind_is_no_place(self):
        path = self.write("senses/long.md", "more than four bytes\n")
        with mock.patch.object(quotes, "TEXT_LIMIT", 4):
            self.assertIsNone(quotes.read_source(path))
        self.assertIsNone(quotes.read_source(os.path.join(self.root, "senses", "nowhere.md")))
        self.assertIsNone(quotes.Source("plain", "some words").near({"t1": "00:10"}))
        self.assertIsNone(quotes.read_source(os.path.join(self.root, "senses", "talk.md")).near({"p1": "2"}))
        self.assertEqual(quotes.find("cat", "concat cat", 0), (7, 10))  # never the end of another word

    def test_two_episodes_of_one_input_read_it_once_and_the_text_says_what_was_skipped_and_cut(self):
        self.write("cortex/episodes/talk.md", episode('"Welcome. Today I want ... talk about spacing" (00:10)\n'))
        self.write("cortex/episodes/again.md", episode('"I would never tell you to cram" (03:00)\n', title="Again"))
        self.write("cortex/episodes/own.md", episode('"my own words here"\n', title="Own", input=""))
        with mock.patch.object(quotes, "read_source", wraps=quotes.read_source) as read:
            result = quotes.check(self.root, quotes.Vault(self.root).of_type("episode"), True)
        self.assertEqual(read.call_count, 1)
        self.assertEqual((result["checked"]["episodes"], result["problems"]), (2, []))
        text = run_brain(self.root, "quotes", "--show-cuts").stdout
        self.assertIn("not checked: cortex/episodes/own.md: no input", text)
        self.assertIn('cut cortex/episodes/talk.md:12 "Welcome. Today I want ... talk about spacing" leaves out: to',
                      text)

    def test_named_pages_only_and_only_episodes(self):
        self.write("cortex/episodes/talk.md", episode('"spacing doubles retention every time"\n'))
        self.write("cortex/episodes/other.md", episode('"Welcome. Today I want to talk"\n', title="Other"))
        self.write("cortex/concepts/spacing.md", page("concept", "x\n", title="Spacing", status="established"))
        self.assertEqual(self.quotes("other"), (0, {"checked": {"episodes": 1, "quotes": 1, "positions": 0},
                                                    "problems": [], "skipped": [], "cuts": []}))
        self.assertEqual(self.quotes("talk")[0], 1)
        for name, why in (("spacing", "is a concept; quotations are checked on episodes"), ("nope", "no page named nope")):
            r = run_brain(self.root, "quotes", name)
            self.assertEqual(r.returncode, 1, name)
            self.assertIn(why, r.stderr)

    def test_check_lists_them_and_still_passes(self):
        self.write("cortex/episodes/talk.md", episode('"spacing doubles retention every time" (01:30)\n\n'
                                                      '"I would never tell you to cram" (00:10)\n'))
        self.write("hippocampus/index.md", page("index", "\n- [[talk]] - A talk.\n"))
        r = run_brain(self.root, "check", "--json")
        self.assertEqual(json.loads(r.stdout)["quotes"], [
            "cortex/episodes/talk.md:12: missing: not in senses/talk.md",
            "cortex/episodes/talk.md:14: elsewhere: in senses/talk.md, but not at 00:10"])
        self.assertEqual(r.returncode, 0, r.stdout)  # a warning for now: no brain fails on what it held before
        self.assertIn("or not where they say (`brain quotes` for each): 2", run_brain(self.root, "check").stdout)

    def test_an_episode_is_told_as_it_is_written(self):
        bad = self.write("cortex/episodes/talk.md", episode('"spacing doubles retention every time" (01:30)\n'))
        for name, args in (("validate_page.py", ()), ("gate.py", ("post",))):
            r = subprocess.run([sys.executable, os.path.join(HOOKS, name), *args], text=True, capture_output=True,
                               input=json.dumps({"tool_name": "Write", "tool_input": {"file_path": bad}}),
                               env=dict(os.environ, CLAUDE_PROJECT_DIR=self.root))
            self.assertEqual(r.returncode, 2, name)
            self.assertIn('line 12: missing "spacing doubles retention every time": not in senses/talk.md', r.stderr)
            self.assertIn("fix the episode, never the input", r.stderr)
        good = self.write("cortex/episodes/good.md", episode('"Welcome. Today I want to talk" (00:10)\n', title="Good"))
        concept = self.write("cortex/concepts/spacing.md", page(
            "concept", '\n"words in no input at all" said someone.\n', title="Spacing", summary="Spacing.",
            created="2026-01-01", updated="2026-01-01", status="established"))
        for path in (good, concept):
            self.assertEqual(self.run_hook("validate_page.py", {"tool_name": "Write", "tool_input": {"file_path": path}})
                             .returncode, 0, path)
