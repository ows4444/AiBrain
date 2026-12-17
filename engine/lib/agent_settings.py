"""Each agent's model and effort in this brain: its file's defaults, then the brain's own page over them.

The agents are the plugin's (engine/agents/*.md). Each file says its `model` (and may say its `effort`) and its
`group`: `writes` (it writes pages), `judges` (its verdict is relied on) or `lists` (it reads and reports).
A brain sets its own in hippocampus/agents.md, which the session writes on the owner's yes (`/setup`):

    ## Preset

    - balanced

    ## Agents

    - critic: model inherit, effort high

A preset (PRESETS) gives each group a model and an effort; `balanced`, and a brain with no page, keep each
file's own. A line under `## Agents` sets one agent, the model, the effort or both, over the preset. Models
are Claude Code's (`haiku`, `sonnet`, `opus`, `fable`, a full model id, or `inherit`, the session's own);
efforts are `low` to `max`, or `inherit`, which passes none. A line this cannot read is listed
(`problems`), and not used.

What a skill passes at a handoff (CLAUDE.md > Rules) is `pass`: the model and the effort, None for `inherit`.
"""
import difflib
import os
import re

from vault_model import parse_frontmatter

AGENTS_PATH = os.path.join("hippocampus", "agents.md")
AGENTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agents")
MODELS = ("haiku", "sonnet", "opus", "fable", "inherit")
FULL_MODEL = re.compile(r"^claude-[a-z0-9.-]+$")
EFFORTS = ("low", "medium", "high", "xhigh", "max", "inherit")
GROUPS = ("writes", "judges", "lists")
PRESETS = {
    "thrifty": {"writes": ("sonnet", "low"), "judges": ("sonnet", "medium"), "lists": ("haiku", "low")},
    "balanced": {},
    "thorough": {"writes": ("inherit", "high"), "judges": ("inherit", "high"), "lists": ("sonnet", "medium")},
}
# What an agent that must never reach a page is denied (the questioner, the grader). Claude Code gives no way to
# grant an agent no tools, and one with no `tools:` line inherits every tool it is not denied: so each tool that
# reads or writes a file, runs a command (Monitor does, PowerShell on Windows), reaches the web, starts an agent
# (Task is Agent's older name), loads a tool, or reads an MCP server (the brain's own `recall` among them, and MCP
# resources, whose tools do not begin with mcp__). A name this version does not have is ignored.
PAGELESS = ("Read", "Write", "Edit", "MultiEdit", "NotebookEdit", "NotebookRead", "Glob", "Grep", "LS", "Bash",
            "BashOutput", "PowerShell", "Monitor", "WebFetch", "WebSearch", "Agent", "Task", "Skill", "ToolSearch",
            "ListMcpResourcesTool", "ReadMcpResourceTool", "mcp__*")
SECTION = r"^## {}[ \t]*\n(.*?)(?=^## |\Z)"
ITEM = re.compile(r"^[-*]\s+(.*?)\s*$")
LINE = re.compile(r"^([\w-]+)\s*:\s*(.+)$")
PART = re.compile(r"^(model|effort)\s+(\S+)$")


def defaults():
    """{agent: {model, effort, group}} from the plugin's agent files, in name order."""
    out = {}
    for name in sorted(os.listdir(AGENTS_DIR)):
        if name.endswith(".md"):
            with open(os.path.join(AGENTS_DIR, name), encoding="utf-8") as fh:
                fields, _ = parse_frontmatter(fh.read())
            out[name[:-3]] = {"model": str(fields.get("model") or "inherit"),
                              "effort": str(fields.get("effort") or "inherit"), "group": str(fields.get("group") or "")}
    return out


def model_known(value):
    return value in MODELS or bool(FULL_MODEL.match(value))


def items(text, heading):
    m = re.search(SECTION.format(re.escape(heading)), text, re.S | re.M)
    found = []
    for line in (m.group(1).splitlines() if m else []):
        item = ITEM.match(line.strip())
        if item:
            found.append(item.group(1))
    return found


def read_settings(text, agents):
    """(preset, {agent: {model?, effort?}}, [problem]) from the page's text; `agents` are the names there are."""
    problems, preset = [], "balanced"
    named = [p for p in items(text, "Preset") if p]
    for p in named:
        if p not in PRESETS:
            close = difflib.get_close_matches(p, list(PRESETS), n=1)
            problems.append(f"preset '{p}' is none of {', '.join(PRESETS)}" + (f" (closest: {close[0]})" if close else ""))
    known = [p for p in named if p in PRESETS]
    if len(known) > 1:
        problems.append(f"{len(known)} presets; the first, {known[0]}, is used")
    preset = known[0] if known else preset
    lines = {}
    for item in items(text, "Agents"):
        m = LINE.match(item)
        if not m:
            problems.append(f"cannot read '{item}': a line is `- <agent>: model <model>, effort <effort>`")
            continue
        agent, rest = m.group(1), m.group(2)
        if agent not in agents:
            close = difflib.get_close_matches(agent, list(agents), n=1)
            problems.append(f"'{agent}' is no agent" + (f" (closest: {close[0]})" if close else ""))
            continue
        setting, bad = {}, False
        for part in (p.strip() for p in rest.split(",") if p.strip()):
            pm = PART.match(part)
            if not pm or (pm.group(1) == "model" and not model_known(pm.group(2))) or (
                    pm.group(1) == "effort" and pm.group(2) not in EFFORTS):
                problems.append(f"{agent}: cannot use '{part}' (model: {', '.join(MODELS)} or a full id; effort: "
                                f"{', '.join(EFFORTS)})")
                bad = True
                continue
            setting[pm.group(1)] = pm.group(2)
        if setting and not bad:
            lines[agent] = setting
    return preset, lines, problems


def page_text(root):
    path = os.path.join(root, AGENTS_PATH)
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def settings_of(root):
    """{preset, agents: [{agent, group, model, effort, from, pass}], problems} for the brain at `root`."""
    files = defaults()
    preset, lines, problems = read_settings(page_text(root), files)
    rows = []
    for agent, own in files.items():
        model, effort, source = own["model"], own["effort"], "its file"
        if own["group"] in PRESETS[preset]:
            model, effort = PRESETS[preset][own["group"]]
            source = f"preset {preset}"
        if agent in lines:
            model, effort = lines[agent].get("model", model), lines[agent].get("effort", effort)
            source = "its line"
        rows.append({"agent": agent, "group": own["group"], "model": model, "effort": effort, "from": source,
                     "pass": {"model": None if model == "inherit" else model,
                              "effort": None if effort == "inherit" else effort}})
    return {"preset": preset, "agents": rows, "problems": problems}
