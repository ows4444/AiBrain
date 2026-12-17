"""S5.1: `brain setup`, where each setting stands and how to change it, on one screen. Run: brain test"""
import json
import os
import tempfile
from unittest import mock

from support import TempBrain, ago, page, run_brain, vaultlib

import commands  # noqa: E402  (support puts engine/lib on the path)
import setup  # noqa: E402

POLICY = "\n# Policy\n\n## Allowed\n\n"
JOB = dict(set=False, minutes=None, stale="", blocked="", protected="")


class SetupScreen(TempBrain):
    def found(self):
        return commands.call("setup", [], root=self.root)

    def text(self):
        module, parsed = commands.prepare("setup", [], self.root)
        return module.render(module.run(self.root, parsed), parsed)

    def test_a_new_brain_says_nothing_is_set_and_how_to_set_each(self):
        with mock.patch.object(setup.schedule, "state", lambda root, did: dict(JOB)):
            found, text = self.found(), self.text()
        self.assertEqual({s["name"]: s["state"] for s in found["settings"]}, {
            "sessions kept": "off", "upkeep": "nothing allowed to run with nobody there", "door": "closed",
            "keep-out": "0 phrases", "owner": "nothing known yet", "character": "none: the rules alone",
            "agents": "balanced: each agent as its file says", "numbers": "all at the engine's values"})
        self.assertEqual((found["setup_done"], found["sessions"], found["door"], found["keep_out"], found["goals"]),
                         (None, False, None, 0, 0))
        lines = text.splitlines()
        self.assertTrue(lines[0].endswith(": not done yet (/setup asks, and sets each)"), lines[0])
        self.assertEqual(lines[1], "  sessions kept  off  (! brain allow session)")
        self.assertIn('  keep-out       0 phrases  (! brain keep-out add "...")', lines)
        self.assertEqual(json.loads(run_brain(self.root, "setup", "--json").stdout)["settings"][0]["name"],
                         "sessions kept")

    def test_a_brain_that_is_set_up_says_so_line_by_line(self):
        self.write(vaultlib.POLICY_PATH, page("policy", POLICY + "- session (keep them)\n- index (x)\n- work (x)\n",
                                             title="Policy"))
        self.write("hippocampus/keep-out.md", "# Keep out\n\n## Phrases\n\n- Project Nightjar\n- Dana Reyes\n")
        self.write("OWNER.md", "# Owner\n\nA note on how the file is used.\n\n- A writer who walks the hills of the north "
                               "country every spring.\n\n## Goals\n\n- Finish the book by 2027-06-01\n"
                               "- Learn Welsh (dropped)\n")
        self.write("CHARACTER.md", "# Character\n\nA note.\n\n## Voice\n\n- Warm.\n- Brief.\n")
        self.write("hippocampus/tuning.md", "# Tuning\n\n## Overrides\n\n- checkpoint_inputs = 1 (a test)\n"
                                            "- checkpoint_sleeps = 1 (a test)\n")
        self.write("cortex/episodes/e.md", page("episode", "One.\n", title="E", created=ago(3), updated=ago(3)))
        self.log(f"{ago(2)} sleep 1 episode -> none", f"{ago(1)} owner setup -> sessions on, upkeep at start")
        self.write("hippocampus/agents.md", "---\ntitle: Agents\ntype: agents\n---\n\n## Preset\n\n- thrifty\n\n"
                                            "## Agents\n\n- critic: effort high\n- scout: model haiku\n")
        with tempfile.TemporaryDirectory() as phone:
            os.makedirs(os.path.join(self.root, "inbox"), exist_ok=True)
            os.symlink(phone, os.path.join(self.root, "inbox", ".door"))
            with mock.patch.object(setup.schedule, "state", lambda root, did: dict(JOB, set=True, minutes=15)):
                found = self.found()
        states = {s["name"]: s["state"] for s in found["settings"]}
        self.assertEqual(states["sessions kept"], "on")
        self.assertEqual(states["upkeep"], "index, work allowed; a schedule runs it every 15 minutes")
        self.assertEqual(states["door"], os.path.realpath(phone))
        self.assertEqual(states["keep-out"], "2 phrases")  # how many, never which
        self.assertEqual(states["owner"], "A writer who walks the hills of the north country…, 1 live goal")
        self.assertEqual(states["character"], "3 lines")
        self.assertEqual(states["agents"], "thrifty; set on their own: critic, scout")
        self.assertEqual((found["agents_preset"], found["agents_own"]), ("thrifty", ["critic", "scout"]))
        self.assertEqual(states["numbers"], "2 at this brain's own value; the calibration checkpoint has come")
        self.assertEqual(found["setup_done"], ago(1))
        self.assertEqual({s["name"]: s["change"] for s in found["settings"]}["sessions kept"],
                         "! brain disallow session")

    def test_upkeep_says_what_runs_it_or_why_nothing_can(self):
        self.write(vaultlib.POLICY_PATH, page("policy", POLICY + "- snapshot (x)\n", title="Policy"))
        row = self.found()["settings"][1]  # without `work` nothing carries an allowed action out
        self.assertEqual((row["state"], row["change"]), ("snapshot allowed; but not `work`, which carries them out, so "
                                                         "nothing runs them", "! brain allow work"))
        self.write(vaultlib.POLICY_PATH, page("policy", POLICY + "- snapshot (x)\n- work (x)\n", title="Policy"))
        for job, state, change in (
                (dict(JOB, set=True, minutes=15, blocked="macOS refused"), "a schedule is set and runs nothing",
                 "brain schedule (says why)"),
                (dict(JOB, set=True, minutes=15, stale="gone"), "a schedule is set and runs nothing",
                 "brain schedule (says why)"),
                (dict(JOB, protected="Desktop"), "each session runs a round as it starts (no schedule: the brain is in "
                                                 "~/Desktop, which macOS keeps from one)", "nothing to do"),
                (dict(JOB), "each session runs a round as it starts", "brain schedule --set, for rounds between sessions")):
            with mock.patch.object(setup.schedule, "state", lambda root, did, job=job: job):
                row = self.found()["settings"][1]
            self.assertEqual((row["state"], row["change"]), (f"snapshot, work allowed; {state}", change), job)
        self.write("OWNER.md", "# Owner\n\n_Who you are._\n")  # the template's placeholders say nothing yet
        self.assertEqual(setup.owner_said(self.root), "")
