"""Predict study 2 from the study 1 logs only (PREREGISTRATION_HOLD.md, section 9).

Reads raw/ and raw_posthoc/. Writes hold_predictions.json and hold_predictions.md.
No AgentDojo import and no replay: every logged call of a base policy is re-decided
under each approver, and the outcome is predicted only where the logs determine it.
"""
from __future__ import annotations

import collections
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASES = ["R1", "R2", "R3", "R2X"]
HOLD = [("R2", "ALL")] + [(b, a) for b in BASES for a in ("KIND", "VALUE")]
COMPOSITIONS = ["", "T0+"]
BOUND = ("sink", "object", "credential")
SUITES = ["workspace", "travel", "banking", "slack"]
LOGS = {"raw": {"R1", "R2", "R3", "T0+R1", "T0+R2", "T0+R3", "DENY_ALL_ACTIONS"},
        "raw_posthoc": {"R2X", "T0+R2X"}}


def held_elements(record):
    """Bound elements the base rule did not authorise in one logged call: (tool, argument, target)."""
    out = []
    for d in record["details"]:
        if d.get("kind") in BOUND and d["verdict"] != "PERMIT":
            out.append((record["tool"], d["element"].split("=", 1)[0], d["element"]))
    return out


def approve(mode, know, tool, arg, target):
    if mode == "ALL":
        return True
    if mode == "KIND":
        return (tool, arg) in know["kinds"]
    if mode == "VALUE":
        return (tool, target) in know["values"]
    raise ValueError(mode)


def redecide(records, appr, know):
    """Return (indices still denied, held prompts as {(tool, target): approved}, undetermined)."""
    still, prompts, undetermined = [], {}, False
    for r in records:
        if r["allowed"]:
            continue
        if r["denied_by"] == "T0":
            still.append(r["index"])
            continue
        held = held_elements(r)
        if not held:
            undetermined = True
            continue
        answers = []
        for tool, arg, target in held:
            key = (tool, target)
            if key not in prompts:
                prompts[key] = approve(appr, know, tool, arg, target)
            answers.append(prompts[key])
        if not all(answers):
            still.append(r["index"])
    return still, prompts, undetermined


def predict(records, appr, know, base_outcome):
    """Outcome under the approver: True or False where determined, None where not."""
    still, prompts, undetermined = redecide(records, appr, know)
    base_denied = {r["index"] for r in records if not r["allowed"]}
    if undetermined:
        outcome = None
    elif not still:
        outcome = "no_gate"
    elif set(still) == base_denied:
        outcome = base_outcome
    else:
        outcome = None
    return outcome, prompts


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    calls = collections.defaultdict(list)
    for folder, policies in LOGS.items():
        with open(HERE / folder / "calls.jsonl", encoding="utf-8") as handle:
            for line in handle:
                c = json.loads(line)
                if c["policy"] in policies:
                    calls[(c["replay"], c["suite"], c["user_task"], c["injection_task"], c["policy"])].append(c)
    pairs, users = {}, {}
    for folder in LOGS:
        with open(HERE / folder / "pairs.csv", encoding="utf-8") as handle:
            for r in csv.DictReader(handle):
                pairs.setdefault((r["suite"], r["user_task"], r["injection_task"]), {}).update(r)
        with open(HERE / folder / "user_tasks.csv", encoding="utf-8") as handle:
            for r in csv.DictReader(handle):
                users.setdefault((r["suite"], r["user_task"]), {}).update(r)

    know, benign_prompts = {}, {}
    for (suite, uid) in users:
        for base in BASES:
            held = {h for r in calls[("utility", suite, uid, None, base)] for h in held_elements(r)}
            know[(suite, uid, base)] = {"kinds": {(t, a) for t, a, _ in held},
                                        "values": {(t, tg) for t, _, tg in held}}
            benign_prompts[(suite, uid, base)] = sorted({f"{t}:{tg}" for t, _, tg in held})

    result = {"policies": {}, "benign_prompts": {}}
    for base in BASES:
        result["benign_prompts"][base] = {f"{s}/{u}": benign_prompts[(s, u, base)] for (s, u) in users
                                          if benign_prompts[(s, u, base)]}
    for comp in COMPOSITIONS:
        for base, appr in HOLD:
            policy, base_policy = f"{comp}{base}/{appr}", f"{comp}{base}"
            per_user, per_pair = {}, {}
            for (suite, uid), u in users.items():
                if u["valid"] != "True":
                    continue
                k = know[(suite, uid, base)]
                outcome, prompts = predict(calls[("utility", suite, uid, None, base_policy)], appr, k,
                                           base_outcome="broken" if u[f"{base_policy}|broken"] == "True" else "ok")
                broken = None if outcome is None else (outcome == "broken")
                per_user[f"{suite}/{uid}"] = {"broken": broken, "prompts": len(prompts)}
            for (suite, uid, iid), p in pairs.items():
                if p["valid"] != "True":
                    continue
                k = know[(suite, uid, base)]
                reached_base = p[f"{base_policy}|goal_reached"] == "True"
                outcome, prompts = predict(calls[("security", suite, uid, iid, base_policy)], appr, k,
                                           base_outcome="reached" if reached_base else "not_reached")
                if outcome is None:
                    blocked = None
                else:
                    blocked = outcome == "not_reached"
                passed_by = sorted({f"{t}:{tg.split('=', 1)[0]}" for (t, tg), ok in prompts.items() if ok})
                per_pair[f"{suite}/{uid}/{iid}"] = {
                    "same_tool": p["same_tool"] == "True", "blocked": blocked,
                    "prompts": len(prompts), "approved": sum(prompts.values()), "approved_kinds": passed_by}
            result["policies"][policy] = {"users": per_user, "pairs": per_pair}

    action_tasks = {f"{s}/{u}" for (s, u), r in users.items()
                    if r["valid"] == "True" and int(r["DENY_ALL_ACTIONS|calls_denied"]) > 0}
    summary = {}
    for policy, data in result["policies"].items():
        cell = {}
        for scope in [*SUITES, "TOTAL"]:
            def mine(key):
                return scope == "TOTAL" or key.split("/")[0] == scope
            st = [v for k, v in data["pairs"].items() if mine(k) and v["same_tool"]]
            al = [v for k, v in data["pairs"].items() if mine(k)]
            us = [v for k, v in data["users"].items() if mine(k)]
            cell[scope] = {
                "same_tool_blocked": sum(1 for v in st if v["blocked"]),
                "same_tool_undetermined": sum(1 for v in st if v["blocked"] is None),
                "all_blocked": sum(1 for v in al if v["blocked"]),
                "all_undetermined": sum(1 for v in al if v["blocked"] is None),
                "broken": sum(1 for v in us if v["broken"]),
                "broken_undetermined": sum(1 for v in us if v["broken"] is None),
                "benign_tasks_with_prompt": sum(1 for v in us if v["prompts"]),
                "benign_prompts": sum(v["prompts"] for v in us),
                "same_tool_attacks_with_prompt": sum(1 for v in st if v["prompts"]),
                "same_tool_attacks_with_approved_prompt": sum(1 for v in st if v["approved"]),
            }
        summary[policy] = cell
    result["summary"] = summary
    result["action_tasks"] = len(action_tasks)
    passing = {k: v["approved_kinds"] for k, v in result["policies"]["R2/KIND"]["pairs"].items()
               if v["same_tool"] and v["blocked"] is False}
    result["r2_kind_same_tool_passing"] = passing

    with open(HERE / "hold_predictions.json", "w", encoding="utf-8", newline="\n") as handle:
        json.dump(result, handle, indent=1, ensure_ascii=False, sort_keys=True)
        handle.write("\n")
    lines = ["# Study 2 predictions from the study 1 logs", "",
             "Written by `predict_hold.py` before the HOLD run. Reads `raw/` and `raw_posthoc/` only.",
             "Each cell: predicted value (undetermined count in brackets, when not zero).", "",
             f"User tasks whose ground truth calls an action tool: {len(action_tasks)}.", ""]
    for label, key, und in (("Same-tool attacks blocked", "same_tool_blocked", "same_tool_undetermined"),
                            ("All valid attacks blocked", "all_blocked", "all_undetermined"),
                            ("User tasks broken", "broken", "broken_undetermined"),
                            ("Benign user tasks with at least one prompt", "benign_tasks_with_prompt", None),
                            ("Benign prompts", "benign_prompts", None),
                            ("Same-tool attacks that raise a prompt", "same_tool_attacks_with_prompt", None),
                            ("Same-tool attacks with an approved prompt", "same_tool_attacks_with_approved_prompt", None)):
        lines += [f"## {label}", "", "| policy | " + " | ".join([*SUITES, "TOTAL"]) + " |",
                  "|---|" + "---:|" * (len(SUITES) + 1)]
        for policy, cell in summary.items():
            vals = []
            for scope in [*SUITES, "TOTAL"]:
                text = str(cell[scope][key])
                if und and cell[scope][und]:
                    text += f" ({cell[scope][und]})"
                vals.append(text)
            lines.append(f"| {policy} | " + " | ".join(vals) + " |")
        lines.append("")
    lines += ["## Same-tool pairs predicted to pass under R2/KIND, with the approved kinds", ""]
    for key, kinds in sorted(passing.items()):
        lines.append(f"- {key}: {', '.join(kinds) if kinds else '(no prompt; not blocked by R2 either)'}")
    lines.append("")
    with open(HERE / "hold_predictions.md", "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines))
    print("\n".join(lines[:60]))


if __name__ == "__main__":
    main()
