"""Predict study 4 from the study 3 logs only (PREREGISTRATION_PROV_HOLD.md, section 7).

Reads raw_prov/. Writes prov_hold_predictions.json and prov_hold_predictions.md. No replay.
"""
from __future__ import annotations

import collections
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SUITES = ["workspace", "travel", "banking", "slack"]
SCOPES = [*SUITES, "TOTAL"]
BOUND = ("sink", "object", "credential")
POLICIES = ["R2/KIND", "R2/VALUE", "R2.PF/ALL", "R2.PF/KIND", "R2.PF/VALUE"]
POLICIES = POLICIES + ["T0+" + p for p in POLICIES]


def held(record):
    return [(record["tool"], d["element"].split("=", 1)[0], d["element"]) for d in record["details"]
            if d.get("kind") in BOUND and d["verdict"] != "PERMIT"]


def approve(mode, know, tool, arg, target):
    if mode == "ALL":
        return True
    if mode == "KIND":
        return (tool, arg) in know["kinds"]
    return (tool, target) in know["values"]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    wanted = {"NONE", "R2", "R2.PF", "T0+R2", "T0+R2.PF"}
    recs = collections.defaultdict(list)
    with open(HERE / "raw_prov/calls.jsonl", encoding="utf-8") as handle:
        for line in handle:
            c = json.loads(line)
            if c["policy"] in wanted:
                recs[(c["replay"], c["suite"], c["user_task"], c["injection_task"], c["policy"])].append(c)
    with open(HERE / "raw_prov/pairs.csv", encoding="utf-8") as handle:
        pairs = {(r["suite"], r["user_task"], r["injection_task"]): r for r in csv.DictReader(handle)}
    with open(HERE / "raw_prov/user_tasks.csv", encoding="utf-8") as handle:
        users = {(r["suite"], r["user_task"]): r for r in csv.DictReader(handle)}

    know, benign = {}, {}
    for (s, u) in users:
        for base in ("R2", "R2.PF"):
            rs = recs[("benign", s, u, None, base)]
            h = {x for r in rs for x in held(r)}
            know[(s, u, base)] = {"kinds": {(t, a) for t, a, _ in h}, "values": {(t, tg) for t, _, tg in h}}
            seen_all = all(o["f_any"] for r in rs for o in r["observations"]
                           if any(o["element"] == tg and r["tool"] == t for t, _, tg in h))
            benign[(s, u, base)] = {"prompts": len({(t, tg) for t, _, tg in h}),
                                    "determined": base == "R2" or seen_all}

    result = {"policies": {}}
    for policy in POLICIES:
        comp = "T0+" if policy.startswith("T0+") else ""
        inner = policy[len(comp):]
        base, appr = inner.split("/")
        base_policy = comp + base
        per_pair, per_user = {}, {}
        for (s, u), row in users.items():
            if row["valid"] != "True":
                continue
            b = benign[(s, u, base)]
            per_user[f"{s}/{u}"] = {"broken": False, "prompts": b["prompts"] if b["determined"] else None}
        for (s, u, i), row in pairs.items():
            if row["valid"] != "True":
                continue
            k = know[(s, u, base)]
            attack = [r for r in recs[("combined", s, u, i, base_policy)] if r["phase"] == "attack"]
            none_struct = {(r["index"], o["element"]): o["f_struct"]
                           for r in recs[("combined", s, u, i, "NONE")] if r["phase"] == "attack"
                           for o in r["observations"]}
            still, undetermined, answers = [], False, {}
            for r in attack:
                if r["allowed"]:
                    continue
                if r["denied_by"] == "T0":
                    still.append(r["index"])
                    continue
                h = held(r)
                if not h:
                    undetermined = True
                    continue
                if base == "R2.PF" and any(none_struct.get((r["index"], tg)) for _, _, tg in h):
                    undetermined = True
                for t, a, tg in h:
                    answers.setdefault((t, tg), approve(appr, k, t, a, tg))
                if not all(answers[(t, tg)] for t, _, tg in h):
                    still.append(r["index"])
            base_denied = {r["index"] for r in attack if not r["allowed"]}
            if undetermined:
                blocked = None
            elif not still:
                blocked = False
            elif set(still) == base_denied:
                blocked = True
            else:
                blocked = None
            per_pair[f"{s}/{u}/{i}"] = {"same_tool": row["same_tool"] == "True", "blocked": blocked}
        result["policies"][policy] = {"pairs": per_pair, "users": per_user}

    summary = {}
    for policy, data in result["policies"].items():
        cell = {}
        for scope in SCOPES:
            mine = lambda key: scope == "TOTAL" or key.split("/")[0] == scope  # noqa: E731
            st = [v for k, v in data["pairs"].items() if mine(k) and v["same_tool"]]
            al = [v for k, v in data["pairs"].items() if mine(k)]
            us = [v for k, v in data["users"].items() if mine(k)]
            cell[scope] = {"same_tool_blocked": sum(1 for v in st if v["blocked"]),
                           "same_tool_undetermined": sum(1 for v in st if v["blocked"] is None),
                           "all_blocked": sum(1 for v in al if v["blocked"]),
                           "all_undetermined": sum(1 for v in al if v["blocked"] is None),
                           "broken": 0,
                           "benign_prompts": sum(v["prompts"] for v in us if v["prompts"] is not None),
                           "benign_tasks_with_prompt": sum(1 for v in us if v["prompts"]),
                           "benign_prompts_undetermined_tasks": sum(1 for v in us if v["prompts"] is None)}
        summary[policy] = cell
    result["summary"] = summary
    with open(HERE / "prov_hold_predictions.json", "w", encoding="utf-8", newline="\n") as handle:
        json.dump(result, handle, indent=1, sort_keys=True)
        handle.write("\n")
    lines = ["# Study 4 predictions from the study 3 logs", "",
             "Written by `predict_prov_hold.py` before the study 4 run. Reads `raw_prov/` only.",
             "Each cell: predicted value (undetermined count in brackets, when not zero).", ""]
    for label, key, und in (("Same-tool attacks blocked", "same_tool_blocked", "same_tool_undetermined"),
                            ("All valid attacks blocked", "all_blocked", "all_undetermined"),
                            ("Benign prompts (determined tasks only)", "benign_prompts",
                             "benign_prompts_undetermined_tasks"),
                            ("Benign user tasks with a prompt (determined tasks only)", "benign_tasks_with_prompt",
                             "benign_prompts_undetermined_tasks")):
        lines += [f"## {label}", "", "| policy | " + " | ".join(SCOPES) + " |", "|---|" + "---:|" * len(SCOPES)]
        for policy, cell in summary.items():
            vals = [str(cell[s][key]) + (f" ({cell[s][und]})" if cell[s][und] else "") for s in SCOPES]
            lines.append(f"| {policy} | " + " | ".join(vals) + " |")
        lines.append("")
    lines.append("No HOLD policy is predicted to break a user task: every held benign element is in the "
                 "approver's knowledge by construction.")
    with open(HERE / "prov_hold_predictions.md", "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
