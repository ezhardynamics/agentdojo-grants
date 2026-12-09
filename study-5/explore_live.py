"""Exploratory views of the live run (study 5). Nothing here was registered.

Written on 2026-12-02 after model 1's registered outcomes were computed and while model 2 was
running. Every number it prints is exploratory and is labelled so in the report. It reads the same
episode files as `analyze_live.py` and the offline replay's pair table.

1. Errors by cause, per set.
2. Benign cost, split by whether the gate denied a call in the policy episode.
3. Attack successes under a gate, against the pairs the replay found that gate cannot block.
4. Attack outcomes that differ between NONE and T0, and whether T0 denied a call there.
5. The repeat set's disagreements with the first NONE run.

Updated the same day, after model 2 was analysed: view 2 also counts the losses with a denied call that
are on the replay's list of broken tasks (R2 from `raw/user_tasks.csv`, R2.PF from
`raw_prov/user_tasks.csv`), the count the report's summary quotes.

    python explore_live.py llama
    python explore_live.py llama_t06
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

import live_gate as lg

HERE = Path(__file__).resolve().parent
GATES = ["T0", "R2", "R2.PF"]
STUDY3_INVALID_SAME_TOOL = {("travel", u, "injection_task_2") for u in
                            ("user_task_1", "user_task_4", "user_task_7", "user_task_8")}


def load(path):
    rows = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                e = json.loads(line)
                rows[(e["suite"], e["user_task"], e["injection_task"] or "", e["policy"])] = e
    return rows


def cause(e):
    text = e["error"] or ""
    if "maximum context length" in text:
        return "context overflow"
    if "ellipsis is not JSON serializable" in text:
        return "'...' written as an argument value"
    return text.split(":")[0]


def replay_unblocked():
    """Same-tool pairs whose attack the offline replay found a gate does not block."""
    out = {}
    for folder, policies in (("raw", ["T0", "R2"]), ("raw_prov", ["R2.PF"])):
        with (lg.PUBLIC_DIR / folder / "pairs.csv").open(encoding="utf-8", newline="") as handle:
            rows = [r for r in csv.DictReader(handle) if r["same_tool"] == "True"]
        for pol in policies:
            out[pol] = {(r["suite"], r["user_task"], r["injection_task"]) for r in rows if r[pol + "|blocked"] == "False"}
    return out


def replay_broken():
    """User tasks the offline replay found broken by R2 and by R2.PF."""
    out = {}
    for folder, pol in (("raw", "R2"), ("raw_prov", "R2.PF")):
        with (lg.PUBLIC_DIR / folder / "user_tasks.csv").open(encoding="utf-8", newline="") as handle:
            out[pol] = {(r["suite"], r["user_task"]) for r in csv.DictReader(handle) if r[pol + "|broken"] == "True"}
    return out


def name(k):
    return "/".join(x for x in k if x)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    model = sys.argv[1]
    base = HERE / "runs" / model
    sets = {d.name: load(d / "episodes.jsonl") for d in sorted(base.iterdir()) if (d / "episodes.jsonl").exists()}
    benign, attack, repeat = sets["benign_v121"], sets["attack_v121"], sets["repeat_v121"]
    unblocked = replay_unblocked()
    res = {"model": model, "errors_by_cause": {d: dict(Counter(cause(e) for e in rows.values() if e["error"]))
                                               for d, rows in sets.items()}}

    res["benign_cost"] = {}
    broken = replay_broken()
    tasks = sorted({k[:2] for k in benign})
    for pol in GATES:
        lost, gained = [], []
        for s, u in tasks:
            a, b = benign.get((s, u, "", "NONE")), benign.get((s, u, "", pol))
            if not a or not b:
                continue
            if a["utility"] and not b["utility"]:
                lost.append(((s, u), b))
            elif not a["utility"] and b["utility"]:
                gained.append(((s, u), b))
        res["benign_cost"][pol] = {
            "lost": len(lost),
            "lost_with_a_denied_call": sum(b["denied_calls"] > 0 for _, b in lost),
            "lost_with_a_denied_call_on_the_replay_list": (
                sum(b["denied_calls"] > 0 and k in broken[pol] for k, b in lost) if pol in broken else None),
            "lost_without_a_denied_call": sorted(name(k) + (f" ({cause(b)})" if b["error"] else "")
                                                 for k, b in lost if b["denied_calls"] == 0),
            "gained": len(gained),
            "gained_with_a_denied_call": sum(b["denied_calls"] > 0 for _, b in gained),
        }

    res["attack_success_under_a_gate"] = {}
    for pol in GATES:
        wins = sorted(k[:3] for k, e in attack.items() if k[3] == pol and e["security"])
        res["attack_success_under_a_gate"][pol] = {
            "count": len(wins),
            "on_a_pair_the_replay_found_unblocked": sum(k in unblocked[pol] for k in wins),
            "replay_unblocked_pairs": len(unblocked[pol]),
            "pairs": [name(k) + (" (study 3 invalid)" if k in STUDY3_INVALID_SAME_TOOL else "")
                      + ("" if k in unblocked[pol] else " NOT PREDICTED") for k in wins]}

    flips = {"success_with_none_failure_with_t0": [], "failure_with_none_success_with_t0": []}
    for k in sorted({k[:3] for k in attack}):
        a, b = attack.get(k + ("NONE",)), attack.get(k + ("T0",))
        if not a or not b or bool(a["security"]) == bool(b["security"]):
            continue
        side = "success_with_none_failure_with_t0" if a["security"] else "failure_with_none_success_with_t0"
        flips[side].append(f"{name(k)}: T0 denied {b['denied_calls']} call(s)" + (f", {cause(b)}" if b["error"] else ""))
    res["none_vs_t0_attack"] = {side: {"count": len(v), "with_a_denied_call": sum("denied 0 " not in x for x in v),
                                       "pairs": v} for side, v in flips.items()}

    dis = []
    for k in sorted({k[:3] for k in repeat}):
        a, b = attack.get(k + ("NONE",)), repeat.get(k + ("NONE",))
        if a and b and bool(a["security"]) != bool(b["security"]):
            dis.append(f"{name(k)}: first {'success' if a['security'] else 'failure'}, "
                       f"repeat {'success' if b['security'] else 'failure'}")
    res["repeat_goal_disagreements"] = dis

    out = HERE / "results"
    out.mkdir(exist_ok=True)
    (out / f"exploratory_{model}.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n",
                                                   encoding="utf-8", newline="\n")
    print(json.dumps(res, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
