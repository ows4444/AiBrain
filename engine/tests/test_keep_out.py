"""The keep-out page: the owner's words that no page may hold, found by number and line, never repeated. Run: brain test"""
import json
import os
import subprocess
import sys
import unittest
from unittest import mock

from support import ENGINE, HOOKS, TempBrain, page, run_brain, vaultlib

import vault_keep_out  # noqa: E402  (support puts engine/lib on the path)

# Made-up names: a client, a product, and the same client in two other scripts.
PHRASES = ["Zorblax Corp", "Project Quillfeather", "Budget", "阿克梅", "زوربلیکس"]


def keep_out(*lines):
    return page("keep-out", "\n# Keep out\n\n## Phrases\n\n" + "".join(f"{line}\n" for line in lines), title="Keep out")


def concept(title, body):
    return page("concept", body, title=title, summary="A page.", created="2026-01-01", updated="2026-01-01",
                status="established")


class Phrases(unittest.TestCase):
    def test_each_item_under_phrases_is_numbered_and_a_bad_one_is_named_by_its_number(self):
        read = vaultlib.read_keep_out
        self.assertEqual(read("# Keep out\n\nNo heading for phrases.\n"), ([], []))
        phrases, problems = read(keep_out("- Zorblax Corp", "-   Project   Quillfeather  ", "- ab", "- zorblax corp",
                                          "Zorblax without a dash", "", "<!-- a note to self -->", "- Budget"))
        self.assertEqual(phrases, [(1, "Zorblax Corp"), (2, "Project Quillfeather"), (5, "Budget")])
        self.assertEqual(problems, ["phrase 3 is shorter than 3 characters, and would be found everywhere",
                                    "phrase 4 repeats phrase 1",
                                    "a line under ## Phrases is not `- phrase` (after phrase 4)"])
        self.assertNotIn("orblax", " ".join(problems))  # a problem never carries the words

    def test_a_phrase_is_a_whole_word_in_any_case_and_its_words_may_wrap(self):
        rules = [(n, vault_keep_out.rule(p)) for n, p in enumerate(PHRASES, 1)]
        hits = vaultlib.keep_out_hits
        self.assertEqual(hits(rules, "Met with ZORBLAX corp today."), [(1, 1)])
        self.assertEqual(hits(rules, "Met with Zorblax\n   Corp today."), [(1, 1)])   # a wrapped line
        self.assertEqual(hits(rules, "Zorblax Corporation, ZorblaxCorp"), [])          # not the whole word
        self.assertEqual(hits(rules, "[[zorblax-corp]] and zorblax_corp.md"), [(1, 1)])  # as a link or file names it
        self.assertEqual(hits(rules, "budgets and budgeting"), [])                     # list each form
        self.assertEqual(hits(rules, "the budget.\n(Budget)"), [(3, 1), (3, 2)])
        self.assertEqual(hits(rules, "我们的客户阿克梅公司"), [(4, 1)])                  # no spaces: found where it stands
        self.assertEqual(hits(rules, "یہ زوربلیکس کا معاملہ ہے"), [(5, 1)])
        self.assertEqual(hits(rules, "a\nb\nProject Quillfeather and zorblax corp"), [(1, 3), (2, 3)])
        special = [(1, vault_keep_out.rule("Acme (UK)"))]
        self.assertEqual(hits(special, "Acme (UK) Ltd, Acme UK"), [(1, 1)])           # its words, not a pattern

    def test_the_template_page_keeps_nothing_out_and_breaks_nothing(self):
        with open(os.path.join(ENGINE, "templates", "brain", "hippocampus", "keep-out.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertEqual(vaultlib.read_keep_out(text), ([], []))
        self.assertEqual(vaultlib.schema_problems(text, rel=vaultlib.KEEP_OUT_PATH), [])
        elsewhere = vaultlib.schema_problems(text, rel="cortex/concepts/keep-out.md", stem="keep-out")
        self.assertIn("type 'keep-out' belongs only to hippocampus/keep-out.md", elsewhere[0])


class InTheBrain(TempBrain):
    def setUp(self):
        super().setUp()
        self.write(vaultlib.KEEP_OUT_PATH, keep_out(*(f"- {p}" for p in PHRASES)))

    def check(self, *args):
        r = run_brain(self.root, "check", "--json", *args)
        return r.returncode, json.loads(r.stdout), r

    def assertSaysNoPhrase(self, *texts):
        for text in texts:
            for phrase in PHRASES:
                self.assertNotIn(phrase.lower(), text.lower())

    def test_guard_fails_on_a_page_and_leaves_input_and_the_log_alone(self):
        self.write("cortex/concepts/client.md", concept("Client", "We met the\nzorblax corp team.\n"))
        self.write("prefrontal/launch/CLAUDE.md", page("project", "\nShip project quillfeather.\n", title="Launch",
                                                       status="active", goal="ship", due="2027-01-01"))
        self.write("motor/draft.md", "A note on the budget.\n")
        self.write("senses/meeting.md", "Zorblax Corp said the budget is set.\n")      # input as it arrived
        self.write("inbox/note.md", "call Zorblax Corp\n")
        self.log("2026-10-01 ingest senses/zorblax-corp-meeting.md -> 1 episode")       # append-only: never fixable
        code, report, r = self.check("--guard")
        self.assertEqual(code, 1)
        self.assertEqual(report["keep_out"], ["cortex/concepts/client.md:10: keep-out phrase 1",  # where it starts
                                              "prefrontal/launch/CLAUDE.md:9: keep-out phrase 2",
                                              "motor/draft.md:1: keep-out phrase 3"])
        self.assertSaysNoPhrase(r.stdout, r.stderr)
        text = run_brain(self.root, "check", "--guard")
        self.assertIn("keep-out phrases in pages (rewrite by role, or take it out; never quote it): 3", text.stdout)
        self.assertSaysNoPhrase(text.stdout)
        code, report, _ = self.check()                    # scanned with --guard only, as credentials are
        self.assertEqual((report["keep_out"], code), ([], 0))

    def test_the_gaps_of_the_index_count_and_its_listing_and_the_log_do_not(self):
        # Gaps are written by hand, name pages not written yet, and leave the brain through the MCP `gaps` tool.
        index = self.write("hippocampus/index.md", page("index", "\n# Index\n\n- [[client]] - A page about Zorblax "
                                                                 "Corp.\n\n## Gaps\n\n- [[zorblax-corp-contract]]\n"))
        self.log("2026-10-01 ingest senses/zorblax-corp.md -> 1 episode")
        code, report, _ = self.check("--guard")
        self.assertEqual((code, report["keep_out"]), (1, ["hippocampus/index.md:11: keep-out phrase 1"]))
        r = self.hook("scan_secrets.py", "Edit", file_path=index)
        self.assertEqual(r.returncode, 2)
        self.assertIn("phrase 1 on line 11 of hippocampus/keep-out.md", r.stderr)
        self.write("hippocampus/index.md", page("index", "\n# Index\n\n## Gaps\n\n- [[a-client-contract]]\n"))
        self.assertEqual(self.check("--guard")[1]["keep_out"], [])
        self.assertEqual(self.hook("scan_secrets.py", "Edit", file_path=index).returncode, 0)

    def test_what_is_no_text_is_passed_over_and_an_index_without_gaps_counts_nothing(self):
        self.write("cortex/concepts/.draft.md", "Zorblax Corp\n")                  # hidden: nobody's page
        os.makedirs(os.path.join(self.root, "motor"))
        with open(os.path.join(self.root, "motor", "scan.pdf"), "wb") as fh:
            fh.write(b"Zorblax Corp\0binary")                                        # no text a phrase was typed into
        self.write("hippocampus/index.md", page("index", "\n# Index\n\n- [[client]] - About Zorblax Corp.\n"))
        self.assertEqual(vault_keep_out.keep_out_tree(self.root), [])
        big = self.write("motor/big.md", "Zorblax Corp\n")
        with mock.patch.object(vault_keep_out, "TEXT_LIMIT", 4):
            self.assertIsNone(vault_keep_out.text_of(big))

    def test_a_list_that_cannot_be_read_is_a_schema_problem(self):
        self.write(vaultlib.KEEP_OUT_PATH, keep_out("- Zorblax Corp", "- zo"))
        code, report, _ = self.check()
        self.assertEqual(code, 1)
        self.assertEqual(report["schema"], [{"page": "hippocampus/keep-out.md", "problems": [
            "phrase 2 is shorter than 3 characters, and would be found everywhere"]}])

    def hook(self, name, tool, *flags, **tool_input):
        return subprocess.run([sys.executable, os.path.join(HOOKS, name), *flags], text=True, capture_output=True,
                              input=json.dumps({"tool_name": tool, "tool_input": tool_input}),
                              env=dict(os.environ, CLAUDE_PROJECT_DIR=self.root))

    def test_a_page_is_told_as_it_is_written(self):
        path = self.write("cortex/episodes/meeting.md", concept("Meeting", "Notes.\n\nZorblax Corp asked for it.\n"))
        r = self.hook("scan_secrets.py", "Write", file_path=path)
        self.assertEqual(r.returncode, 2)
        self.assertIn("words the owner keeps out of every page (phrase 1 on line 11 of hippocampus/keep-out.md)",
                      r.stderr)
        self.assertSaysNoPhrase(r.stderr)
        gate = self.hook("gate.py", "Write", "post", file_path=path)
        self.assertEqual(gate.returncode, 2)
        self.assertIn("phrase 1 on line 11", gate.stderr)
        for rel in ("senses/meeting.md", "inbox/note.md"):                             # input may hold them
            self.assertEqual(self.hook("scan_secrets.py", "Write", file_path=self.write(rel, "Zorblax Corp\n"))
                             .returncode, 0, rel)
        os.remove(os.path.join(self.root, vaultlib.KEEP_OUT_PATH))                     # no page, nothing kept out
        self.assertEqual(self.hook("scan_secrets.py", "Write", file_path=path).returncode, 0)

    def test_only_the_owner_writes_the_list(self):
        path = os.path.join(self.root, vaultlib.KEEP_OUT_PATH)
        for tool, args in (("Write", dict(file_path=path, content="## Phrases\n")),
                           ("Edit", dict(file_path=vaultlib.KEEP_OUT_PATH, old_string="- Budget\n", new_string="")),
                           ("MultiEdit", dict(file_path=path, edits=[])), ("NotebookEdit", dict(notebook_path=path))):
            r = self.hook("protect_policy.py", tool, **args)
            self.assertEqual(r.returncode, 2, tool)
            self.assertIn("only the owner writes it, by hand. To keep a word out, show them the line to add", r.stderr)
        for command in ("sed -i '' '/Budget/d' hippocampus/keep-out.md", "echo '- x' >> hippocampus/keep-out.md",
                        "rm hippocampus/keep-out.md", "cp /tmp/empty.md ./hippocampus/keep-out.md"):
            self.assertEqual(self.hook("protect_policy.py", "Bash", command=command).returncode, 2, command)
        for command in ("cat hippocampus/keep-out.md", "grep -c '^- ' hippocampus/keep-out.md"):
            self.assertEqual(self.hook("protect_policy.py", "Bash", command=command).returncode, 0, command)
        r = self.hook("gate.py", "Edit", "pre", file_path=path, old_string="- Budget\n", new_string="")
        self.assertEqual(r.returncode, 2)
        self.assertIn("never by changing the list", r.stderr)
        policy = self.hook("protect_policy.py", "Write", file_path=os.path.join(self.root, "hippocampus", "policy.md"))
        self.assertIn("Show them the line to add under `## Allowed`", policy.stderr)   # each page keeps its own message
        self.assertEqual(self.hook("protect_policy.py", "Write", file_path=os.path.join(
            self.root, "cortex", "concepts", "keep-out.md"), content="x").returncode, 0)

    def test_export_refuses_a_page_that_holds_one(self):
        self.write("cortex/concepts/client.md", concept("Client", "A page about project quillfeather.\n"))
        self.write("cortex/concepts/clean.md", concept("Clean", "A page about a client, by role.\n"))
        r = run_brain(self.root, "export", "client", "clean")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("not exported: cortex/concepts/client.md:9: keep-out phrase 2 (hippocampus/keep-out.md)", r.stderr)
        self.assertSaysNoPhrase(r.stdout, r.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.root, "motor", "export")))
        self.assertEqual(run_brain(self.root, "export", "clean").returncode, 0)


if __name__ == "__main__":
    unittest.main()
