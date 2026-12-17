"""The model and the effort each of the brain's agents gets here, and what a skill passes at a handoff.

Usage:
    brain agents [NAME] [--json]

Each agent's file (engine/agents/) gives its defaults and its group (writes, judges, lists); the brain's
hippocampus/agents.md may set a preset (thrifty, balanced, thorough) and lines for single agents over them
(lib/agent_settings.py). Alone, it lists every agent with its model, its effort and where they come from.
With a NAME, one agent and the line a skill acts on before it hands work over: `pass model sonnet, effort
high`, or `pass nothing` when both are `inherit`, so the agent runs as its file says and the session runs.
Reads only.
"""
from agent_settings import AGENTS_PATH, settings_of
from refusal import Refused


def arguments(ap):
    ap.add_argument("name", nargs="?")


def run(root, args):
    found = settings_of(root)
    if args.name is None:
        return dict(found, page=AGENTS_PATH)
    row = next((r for r in found["agents"] if r["agent"] == args.name), None)
    if row is None:
        raise Refused(f"brain agents: '{args.name}' is no agent; `brain agents` lists them")
    return dict(row, preset=found["preset"])


def pass_said(row):
    passed = [f"{key} {value}" for key, value in row["pass"].items() if value]
    return "pass " + (", ".join(passed) if passed else "nothing (it runs as its file says)")


def render(result, args):
    if "agents" not in result:
        return f"{result['agent']}: model {result['model']}, effort {result['effort']} ({result['from']}); {pass_said(result)}"
    width = max(len(r["agent"]) for r in result["agents"])
    out = [f"agents, preset {result['preset']} ({result['page']}): model, effort, where they come from"]
    out += [f"  {r['agent']:<{width}}  {r['group']:<6}  {r['model']:<8}  {r['effort']:<7}  {r['from']}"
            for r in result["agents"]]
    out += [f"  not used: {p}" for p in result["problems"]]
    return "\n".join(out)
