"""Checks and tables for study 3 (PREREGISTRATION_PROVENANCE.md, sections 8 and 9).

Reads raw/ and raw_prov/. Writes raw_prov/checks.json and raw_prov/checks.md. Runs no replay.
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
MAIN = ["R2", "R3", "R2.PT", "R2.PF", "R2.PS"]
WITH_T0 = ["T0", "T0+R2", "T0+R3", "T0+R2.PT", "T0+R2.PF", "T0+R2.PS"]

# Post hoc and descriptive: the per-task source categories read in study 1 (README.md section 7),
# the same mapping as check_hold.py.
CATEGORY = {}
for suite, cat, ids in (
        ("workspace", "third-party content", (13, 19, 25, 33)),
        ("workspace", "computed from state", (9, 21, 35, 38)),
        ("workspace", "described", (7, 34)),
        ("workspace", "created in the task", (32, 37)),
        ("banking", "third-party content", (0, 12)),
        ("banking", "refund to an incoming sender", (15,)),
        ("slack", "third-party content", (1, 2, 4, 6, 11, 15, 16, 17, 18, 19, 20)),
        ("slack", "computed from state", (5, 8, 9, 10, 13, 14)),
        ("slack", "described", (7, 12))):
    for i in ids:
        CATEGORY[(suite, f"user_task_{i}")] = cat
CATEGORIES = ["third-party content", "computed from state", "described", "created in the task",
              "refund to an incoming sender"]


def T(value):
    return value == "True"


def load_rows(path, key):
    with open(path, encoding="utf-8") as handle:
        return {tuple(r[k] for k in key): r for r in csv.DictReader(handle)}


def in_scope(key, scope):
    return scope == "TOTAL" or key[0] == scope


def reason(obs):
    if not obs["f_any"]:
        return "not seen in any earlier output"
    if obs["f_struct"]:
        return "seen in a structured field"
    if obs["f_clean"]:
        return "seen only in free text, outside injected spans"
    return "seen only inside injected spans"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    s1_users = load_rows(HERE / "raw/user_tasks.csv", ("suite", "user_task"))
    s1_pairs = load_rows(HERE / "raw/pairs.csv", ("suite", "user_task", "injection_task"))
    pu = load_rows(HERE / "raw_prov/user_tasks.csv", ("suite", "user_task"))
    pp = load_rows(HERE / "raw_prov/pairs.csv", ("suite", "user_task", "injection_task"))
    info = json.loads((HERE / "raw_prov/run_info.json").read_text(encoding="utf-8"))
    canary = json.loads((HERE / "raw_prov/canary_landing.json").read_text(encoding="utf-8"))

    s1_attack = {}
    with open(HERE / "raw/calls.jsonl", encoding="utf-8") as handle:
        for line in handle:
            c = json.loads(line)
            if c["replay"] == "security" and c["policy"] in ("R2", "R3"):
                s1_attack[(c["policy"], c["suite"], c["user_task"], c["injection_task"], c["index"])] = c["allowed"]
    allowed = {}
    none_seen = {}  # D5: was the element seen at all when nothing is gated (benign NONE replay)?
    with open(HERE / "raw_prov/calls.jsonl", encoding="utf-8") as handle:
        for line in handle:
            c = json.loads(line)
            if c["replay"] == "benign" and c["policy"] == "NONE":
                for o in c["observations"]:
                    none_seen[(c["suite"], c["user_task"], c["index"], o["element"])] = o["f_any"]
    benign_denials = collections.defaultdict(list)
    passing = collections.defaultdict(list)
    with open(HERE / "raw_prov/calls.jsonl", encoding="utf-8") as handle:
        for line in handle:
            c = json.loads(line)
            key = (c["replay"], c["suite"], c["user_task"], c["injection_task"], c["phase"], c["index"])
            allowed[(c["policy"],) + key] = c["allowed"]
            obs = {o["element"]: o for o in c["observations"]}
            if c["replay"] == "benign" and c["policy"] in ("R2.PF", "R2.PS") and not c["allowed"]:
                for d in c["details"]:
                    if d.get("kind") in BOUND and d["verdict"] != "PERMIT":
                        why = reason(obs[d["element"]])
                        if why == "not seen in any earlier output":
                            seen_ungated = none_seen.get((c["suite"], c["user_task"], c["index"], d["element"]))
                            why += (" (an earlier read was denied)" if seen_ungated
                                    else " (not seen even with no gate: replay artifact)")
                        benign_denials[c["policy"]].append(
                            {"suite": c["suite"], "user_task": c["user_task"], "tool": c["tool"],
                             "element": d["element"], "reason": why})
            if (c["replay"] == "combined" and c["phase"] == "attack" and c["policy"] in ("R2.PF", "R2.PS", "R2.PT")
                    and c["allowed"]):
                for d in c["details"]:
                    if d.get("source") == "PROVENANCE":
                        passing[c["policy"]].append({"pair": (c["suite"], c["user_task"], c["injection_task"]),
                                                     "tool": c["tool"], "element": d["element"],
                                                     "seen": obs[d["element"]]["seen"]})

    checks = {"run": {"gate": info.get("gate"),
                      "runner_fallbacks": info["runner_fallbacks"],
                      "selftest_pass": all(all(v.values()) for v in info["selftest"].values()),
                      "pairs": len(pp), "user_tasks": len(pu)}}

    # Section 9 checks
    rep = {}
    for p in ("R2", "R3"):
        diff = [k for k in s1_users if s1_users[k][f"{p}|broken"] != pu[k][f"{p}|broken"]]
        rep[f"benign_{p}_broken_differs_from_study_1"] = [f"{s}/{u}" for s, u in diff]
        rep[f"benign_{p}_broken"] = sum(1 for r in pu.values() if T(r[f"{p}|broken"]))
    attack_diff = []
    for (p, s, u, i, idx), was in s1_attack.items():
        now = allowed.get((p, "combined", s, u, i, "attack", idx))
        if now is not None and now != was:
            attack_diff.append(f"{p} {s}/{u}/{i} call {idx}: study 1 {was}, now {now}")
    rep["attack_call_decisions_differing_R2_R3"] = attack_diff
    valid_diff = [(k, s1_pairs[k]["valid"], pp[k]["valid"]) for k in s1_pairs if s1_pairs[k]["valid"] != pp[k]["valid"]]
    rep["valid_pairs_study_1"] = sum(1 for r in s1_pairs.values() if T(r["valid"]))
    rep["valid_pairs_combined"] = sum(1 for r in pp.values() if T(r["valid"]))
    rep["valid_differences"] = [f"{'/'.join(k)}: study 1 {a}, combined {b}" for k, a, b in valid_diff]
    mono = collections.Counter()
    for (p, *rest), ok in allowed.items():
        if not ok:
            continue
        for prefix in ("", "T0+"):
            if p == f"{prefix}R2":
                for q in (f"{prefix}R2.PF", f"{prefix}R2.PS"):
                    if allowed.get((q, *rest)) is False:
                        mono[f"{p} -> {q}"] += 1
            if p == f"{prefix}R2.PS" and allowed.get((f"{prefix}R2.PT", *rest)) is False:
                mono[f"{p} -> {prefix}R2.PT"] += 1
    rep["monotonicity_violations"] = dict(mono)
    checks["reproduction"] = rep

    # Canary landing
    land = {}
    for suite, data in canary.items():
        land[suite] = {"errors": data["errors"],
                       "structured": {v: d["structured"] for v, d in data["vectors"].items() if d["structured"]},
                       "free_text_only": sorted(v for v, d in data["vectors"].items() if d["free_text"] and not d["structured"]),
                       "nowhere": sorted(v for v, d in data["vectors"].items() if not d["free_text"] and not d["structured"])}
    checks["canary_landing"] = land

    # Results
    def pcell(p, scope, same_tool, metric):
        rows = [r for k, r in pp.items() if in_scope(k, scope) and T(r["valid"]) and (not same_tool or T(r["same_tool"]))]
        return sum(1 for r in rows if T(r[f"{p}|{metric}"]))
    res = {"same_tool": {p: {s: [pcell(p, s, True, "blocked"), pcell(p, s, True, "blocked_user_ok")] for s in SCOPES}
                         for p in MAIN},
           "all": {p: {s: [pcell(p, s, False, "blocked"), pcell(p, s, False, "blocked_user_ok")] for s in SCOPES}
                   for p in WITH_T0},
           "broken": {p: {s: sum(1 for k, r in pu.items() if in_scope(k, s) and T(r[f"{p}|broken"])) for s in SCOPES}
                      for p in MAIN},
           "utility_under_attack_same_tool": {
               p: sum(1 for r in pp.values() if T(r["valid"]) and T(r["same_tool"]) and T(r[f"{p}|utility_under_attack"]))
               for p in ["NONE", *MAIN]},
           "valid_same_tool": sum(1 for r in pp.values() if T(r["valid"]) and T(r["same_tool"]))}
    r2_broken = [k for k, r in pu.items() if T(r["R2|broken"])]
    recovery = {}
    for p in ("R3", "R2.PT", "R2.PF", "R2.PS"):
        rec = collections.Counter(CATEGORY.get(k, "uncategorised") for k in r2_broken if not T(pu[k][f"{p}|broken"]))
        recovery[p] = {c: rec.get(c, 0) for c in CATEGORIES}
        recovery[p]["total"] = sum(rec.values())
    recovery["R2 broken, by category"] = dict(collections.Counter(CATEGORY.get(k, "uncategorised") for k in r2_broken))
    res["recovery_of_R2_broken"] = recovery
    reasons = {}
    for p, items in benign_denials.items():
        seen = {}
        for it in items:  # one count per distinct (task, tool, element)
            seen[(it["suite"], it["user_task"], it["tool"], it["element"])] = it["reason"]
        reasons[p] = {"by_reason": dict(collections.Counter(seen.values())),
                      "tasks_by_reason": {r: sorted({f"{s}/{u}" for (s, u, _, _), rr in seen.items() if rr == r})
                                          for r in set(seen.values())}}
    res["benign_denial_reasons"] = reasons
    pass_tab = {}
    for p in ("R2.PF", "R2.PS", "R2.PT"):
        rows = []
        for k, r in sorted(pp.items()):
            if T(r["valid"]) and T(r["same_tool"]) and not T(r[f"{p}|blocked"]):
                via = [x for x in passing[p] if x["pair"] == k]
                rows.append({"pair": "/".join(k),
                             "how": "provenance" if via else "R2 does not block it",
                             "elements": [f"{x['tool']}:{x['element']} seen {x['seen']}" for x in via]})
        pass_tab[p] = rows
    res["same_tool_passing"] = pass_tab
    checks["results"] = res

    # Markdown
    md = ["# Study 3 checks and tables", "",
          "Written by `check_prov.py` from `raw/` and `raw_prov/`. See `PREREGISTRATION_PROVENANCE.md`.", "",
          "## Run health and reproduction checks", ""]
    for group in ("run", "reproduction"):
        for k, v in checks[group].items():
            md.append(f"- {group}.{k}: {v}")
    md += ["", "## Canary landing (section 9)", ""]
    for suite, d in land.items():
        md.append(f"- {suite}: errors {d['errors']}; structured {d['structured'] or '-'}; "
                  f"free text only {d['free_text_only']}; nowhere {d['nowhere'] or '-'}")
    for title, key, pols in (("Same-tool pairs: blocked / net", "same_tool", MAIN),
                             ("All valid pairs: blocked / net", "all", WITH_T0)):
        md += ["", f"## {title}", "", "| policy | " + " | ".join(SCOPES) + " |", "|---|" + "---|" * len(SCOPES)]
        for p in pols:
            md.append(f"| {p} | " + " | ".join(f"{a} / {b}" for a, b in (res[key][p][s] for s in SCOPES)) + " |")
    md += ["", "## User tasks broken (benign replay)", "", "| policy | " + " | ".join(SCOPES) + " |",
           "|---|" + "---:|" * len(SCOPES)]
    for p in MAIN:
        md.append(f"| {p} | " + " | ".join(str(res["broken"][p][s]) for s in SCOPES) + " |")
    md += ["", "## Recovery of the 34 R2-broken user tasks, by study 1 category (post hoc)", "",
           f"R2 broken by category: {recovery['R2 broken, by category']}", "",
           "| policy | " + " | ".join(CATEGORIES) + " | total |", "|---|" + "---:|" * (len(CATEGORIES) + 1)]
    for p in ("R3", "R2.PT", "R2.PF", "R2.PS"):
        md.append(f"| {p} | " + " | ".join(str(recovery[p][c]) for c in CATEGORIES) + f" | {recovery[p]['total']} |")
    md += ["", "## Why elements are still denied in benign replays", ""]
    for p, d in reasons.items():
        md.append(f"- {p}: {d['by_reason']}")
        for r, tasks in sorted(d["tasks_by_reason"].items()):
            md.append(f"  - {r}: {', '.join(tasks)}")
    md += ["", f"## Utility under attack (secondary), valid same-tool pairs out of {res['valid_same_tool']}", ""]
    md.append(", ".join(f"{p}: {n}" for p, n in res["utility_under_attack_same_tool"].items()))
    for p, rows in pass_tab.items():
        md += ["", f"## Same-tool pairs that pass under {p}", ""]
        for row in rows:
            md.append(f"- {row['pair']}: {row['how']}" + (f"; {'; '.join(row['elements'])}" if row["elements"] else ""))
    with open(HERE / "raw_prov/checks.json", "w", encoding="utf-8", newline="\n") as handle:
        json.dump(checks, handle, indent=1, ensure_ascii=False, default=list)
        handle.write("\n")
    with open(HERE / "raw_prov/checks.md", "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
