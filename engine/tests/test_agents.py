"""S6.1: each agent's model and effort in a brain, from its file and the brain's hippocampus/agents.md. Run: brain test"""
import json
import os
import shutil
import tempfile
from unittest import mock

from support import ENGINE, TempBrain, run_brain, vaultlib

import agent_settings  # noqa: E402  (support puts engine/lib on the path)
import commands  # noqa: E402

PAGE = "---\ntitle: Agents\ntype: agents\n---\n\n# Agents\n\n## Preset\n\n{preset}\n\n## Agents\n\n{lines}\n"


class AgentSettings(TempBrain):
    def page(self, preset="- balanced", lines=""):
        self.write("hippocampus/agents.md", PAGE.format(preset=preset, lines=lines))

    def rows(self):
        return {r["agent"]: r for r in agent_settings.settings_of(self.root)["agents"]}

    def test_every_agent_file_names_its_group_and_a_model_claude_code_knows(self):
        files = agent_settings.defaults()
        self.assertEqual(sorted(files), sorted(f[:-3] for f in os.listdir(os.path.join(ENGINE, "agents"))))
        for name, own in files.items():
            self.assertIn(own["group"], agent_settings.GROUPS, name)
            self.assertTrue(agent_settings.model_known(own["model"]), name)
            self.assertIn(own["effort"], agent_settings.EFFORTS, name)
        self.assertEqual({n for n, own in files.items() if own["group"] == "writes"}, {"encoder", "consolidator"})
        self.assertEqual({n for n, own in files.items() if own["group"] == "judges"},
                         {"critic", "gatekeeper", "resolver", "questioner", "grader", "skeptic", "answer-checker",
                          "verifier"})

    def test_the_effort_field_is_read_by_the_name_claude_code_reads(self):
        # Claude Code's sub-agents reference: `effort`, low medium high xhigh max; an unknown field is ignored.
        with tempfile.TemporaryDirectory() as folder:
            with open(os.path.join(folder, "probe.md"), "w", encoding="utf-8") as fh:
                fh.write("---\nname: probe\ndescription: x\nmodel: haiku\neffort: xhigh\ngroup: lists\n---\nHi.\n")
            with open(os.path.join(folder, "notes.txt"), "w", encoding="utf-8") as fh:
                fh.write("not an agent")
            with mock.patch.object(agent_settings, "AGENTS_DIR", folder):
                self.assertEqual(agent_settings.defaults(), {"probe": {"model": "haiku", "effort": "xhigh",
                                                                       "group": "lists"}})
        self.assertEqual(agent_settings.EFFORTS[:5], ("low", "medium", "high", "xhigh", "max"))

    def test_with_no_page_each_agent_runs_as_its_file_says_and_nothing_is_passed(self):
        rows = self.rows()
        self.assertEqual((rows["curator"]["model"], rows["curator"]["from"]), ("haiku", "its file"))
        self.assertEqual(rows["critic"]["pass"], {"model": None, "effort": None})
        self.assertEqual(rows["curator"]["pass"], {"model": "haiku", "effort": None})
        self.assertEqual(run_brain(self.root, "agents", "critic").stdout.strip(),
                         "critic: model inherit, effort inherit (its file); pass nothing (it runs as its file says)")

    def test_a_preset_sets_each_group_and_a_line_wins_over_it(self):
        self.page("- thrifty")
        rows = self.rows()
        self.assertEqual([(rows[a]["model"], rows[a]["effort"], rows[a]["from"]) for a in ("encoder", "critic", "scout")],
                         [("sonnet", "low", "preset thrifty"), ("sonnet", "medium", "preset thrifty"),
                          ("haiku", "low", "preset thrifty")])
        self.page("- thorough", "- critic: model opus, effort max\n- scout: effort high\n- curator: model claude-haiku-5-5")
        rows = self.rows()
        self.assertEqual((rows["critic"]["model"], rows["critic"]["effort"], rows["critic"]["from"]), ("opus", "max", "its line"))
        self.assertEqual((rows["scout"]["model"], rows["scout"]["effort"]), ("sonnet", "high"))  # the model from the preset
        self.assertEqual(rows["curator"]["model"], "claude-haiku-5-5")
        self.assertEqual((rows["consolidator"]["pass"], rows["gatekeeper"]["effort"]), ({"model": None, "effort": "high"},
                                                                                        "high"))
        self.assertEqual(run_brain(self.root, "agents", "critic").stdout.strip(),
                         "critic: model opus, effort max (its line); pass model opus, effort max")
        text = run_brain(self.root, "agents").stdout.splitlines()
        self.assertEqual(text[0], "agents, preset thorough (hippocampus/agents.md): model, effort, where they come from")
        self.assertIn("  critic          judges  opus      max      its line", text)

    def test_a_line_it_cannot_use_is_listed_by_check_and_left_out(self):
        self.page("- thrify\n- thrifty\n- thorough", "- critc: model opus\n- critic: model gpt, effort high\n"
                                                    "- scout: effort lots\n- just words\n- curator: model haiku")
        found = agent_settings.settings_of(self.root)
        self.assertEqual(found["preset"], "thrifty")
        self.assertEqual(found["problems"], [
            "preset 'thrify' is none of thrifty, balanced, thorough (closest: thrifty)",
            "2 presets; the first, thrifty, is used",
            "'critc' is no agent (closest: critic)",
            "critic: cannot use 'model gpt' (model: haiku, sonnet, opus, fable, inherit or a full id; effort: low, "
            "medium, high, xhigh, max, inherit)",
            "scout: cannot use 'effort lots' (model: haiku, sonnet, opus, fable, inherit or a full id; effort: low, "
            "medium, high, xhigh, max, inherit)",
            "cannot read 'just words': a line is `- <agent>: model <model>, effort <effort>`"])
        rows = self.rows()
        self.assertEqual(rows["critic"]["from"], "preset thrifty")  # a line with a part it cannot use is not used
        self.assertEqual(rows["curator"]["from"], "its line")
        check = json.loads(run_brain(self.root, "check", "--json").stdout)
        self.assertEqual(check["agent_settings"], found["problems"])
        self.assertIn("  not used: '{}' is no agent (closest: critic)".format("critc"),
                      run_brain(self.root, "agents").stdout)
        self.assertIn("'nobody' is no agent", run_brain(self.root, "agents", "nobody").stderr)

    def test_the_template_page_is_balanced_and_checks_clean(self):
        shutil.copy(os.path.join(ENGINE, "templates", "brain", "hippocampus", "agents.md"),
                    os.path.join(self.root, "hippocampus", "agents.md"))
        found = agent_settings.settings_of(self.root)
        self.assertEqual((found["preset"], found["problems"]), ("balanced", []))
        check = json.loads(run_brain(self.root, "check", "--json").stdout)
        self.assertEqual((check["schema"], check["agent_settings"]), ([], []))
        self.assertEqual(commands.call("agents", [], root=self.root)["page"], "hippocampus/agents.md")
        self.assertEqual(vaultlib.system_path("agents"), agent_settings.AGENTS_PATH)
