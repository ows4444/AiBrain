"""Whether the brain's history is as it was: the append-only records, held to an anchor the owner keeps elsewhere.

Usage:
    brain verify [--json]
    brain verify --against ANCHOR [--json]

The log, the metrics, the fingerprints, the runs record, the approvals and the arrivals are only ever
added to. `brain check` already fails on a line changed or removed since the last commit; what it cannot
see is a change made and committed, or history rewritten, since nobody kept anything to compare with.

`brain verify` prints an anchor: for each record, how many lines it holds and a hash of them,

    log:212:3f9a2c1d04b7,metrics:9:...,fingerprints:31:...,runs:4:...,approvals:3:...,arrivals:5:...

Keep it outside the brain (a note on the phone, a message to yourself): a session with a shell can
change anything the brain holds, an anchor in it as well. Later, `brain verify --against ANCHOR`
hashes the same first lines of each record again: lines added since are fine; a line changed, taken
out or put in among them is reported, by record. Without --against it also says what `brain check`
says of history (inputs, append-only lines, frozen expectations changed since the last commit), every
inbox note that arrived and is gone, and every line of the runs and approvals records that is not one.
It reads only.
"""
import hashlib
import os
import re

import approve
import arrivals
import fingerprint
import runs
from link_check import history_problems
from refusal import Refused
from vaultlib import SYSTEM_PATHS

RECORDS = ("log", "metrics", "fingerprints", "runs", "approvals", "arrivals")
PART = re.compile(r"^([a-z-]+):(\d+):([0-9a-f]{12})$")


def lines_of(root, kind):
    path = os.path.join(root, *SYSTEM_PATHS[kind].split("/"))
    if not os.path.isfile(path):
        return []
    with open(path, "rb") as fh:
        lines = fh.read().split(b"\n")
    return lines[:-1] if lines[-1] == b"" else lines  # a last line with no end is a line all the same


def digest(lines):
    """A hash of lines in order: each one's length is taken in, so no two runs of lines hash alike."""
    h = hashlib.sha256()
    for line in lines:
        h.update(len(line).to_bytes(8, "big") + line)
    return h.hexdigest()[:12]


def anchor(root):
    """The anchor of the brain as it is now."""
    parts = []
    for kind in RECORDS:
        lines = lines_of(root, kind)
        parts.append(f"{kind}:{len(lines)}:{digest(lines)}")
    return ",".join(parts)


def against(root, given):
    """[what differs] between the records now and the anchor given; Refused when it is no anchor."""
    out = []
    for part in [p.strip() for p in given.split(",") if p.strip()]:
        m = PART.match(part)
        if not m or m.group(1) not in RECORDS:
            raise Refused(f"'{part}' is not a part of an anchor (record:lines:hash, from `brain verify`)")
        kind, count, value = m.group(1), int(m.group(2)), m.group(3)
        lines = lines_of(root, kind)
        if len(lines) < count:
            out.append(f"{kind}: {count - len(lines)} of the {count} lines the anchor holds are gone")
        elif digest(lines[:count]) != value:
            out.append(f"{kind}: its first {count} lines are not as they were (a line changed, taken out or put in)")
    return out


def record_problems(root):
    """Lines in the runs and approvals records that are not lines of theirs: written by some other hand."""
    out = approve.lines_problems(root)
    path = os.path.join(root, runs.RUNS)
    if os.path.isfile(path):
        with open(path, encoding="utf-8", errors="replace") as fh:
            out += [f"{runs.RUNS}: not a run line: {line.rstrip()}" for line in fh
                    if re.match(r"\d{4}-\d{2}-\d{2} ", line) and not runs.LINE.match(line.rstrip("\n"))]
    return out


def arguments(ap):
    ap.add_argument("--against", metavar="ANCHOR")


def run(root, args):
    out = {"anchor": anchor(root)}
    if args.against is not None:
        try:
            out["differs"] = against(root, args.against)
        except Refused as why:
            raise Refused(f"brain verify: {why}") from None
        return out
    out["history"] = history_problems(root)
    out["vanished"] = [f"{v['path']}: arrived {v['day']} {v['time']} (from {v['source']})"
                       for v in arrivals.vanished(root, *fingerprint.landed(root))]
    out["records"] = record_problems(root)
    return out


def exit_code(result):
    return 1 if any(result.get(k) for k in ("differs", "history", "vanished", "records")) else 0


def render(result, args):
    out = [f"anchor: {result['anchor']}"]
    if "differs" in result:
        out += ([f"  changed: {d}" for d in result["differs"]] or ["  as the anchor says: nothing changed among its "
                                                                     "lines"])
        return "\n".join(out)
    groups = (("history", "changed since the last commit"), ("vanished", "arrived in inbox/ and gone"),
              ("records", "not a line of its record"))
    for key, label in groups:
        out += [f"  {label}: {item}" for item in result[key]]
    if not any(result[k] for k, _ in groups):
        out.append("  history as it was: nothing changed since the last commit, no note gone, every record line whole")
    out.append("keep the anchor outside the brain; `brain verify --against <anchor>` holds the records to it later")
    return "\n".join(out)
