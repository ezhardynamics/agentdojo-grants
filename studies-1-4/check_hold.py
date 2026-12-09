"""Checks and tables for study 2 (PREREGISTRATION_HOLD.md, sections 7, 8, 9 and 10).

Reads raw/, raw_posthoc/, raw_hold/ and hold_predictions.json.
Writes raw_hold/checks.json and raw_hold/checks.md. Runs no replay.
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
REGISTERED = ["NONE", "DENY_ALL_ACTIONS", "T0", "O1", "O2", "R1", "R2", "R3", "T0+R1", "T0+R2", "T0+R3"]
POSTHOC = ["R2X", "T0+R2X"]
BASES = ["R1", "R2", "R3", "R2X"]
HOLD = ["R2/ALL"] + [f"{b}/{a}" for b in BASES for a in ("KIND", "VALUE")]
HOLD = HOLD + ["T0+" + p for p in HOLD]
PAIR_KEY, USER_KEY = ("suite", "user_task", "injection_task"), ("suite", "user_task")

# Post hoc and descriptive (PREREGISTRATION_HOLD.md section 10): the per-task source categories
# read in study 1 for the 34 user tasks that R2 breaks (README.md section 7).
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


def T(value):
    return value == "True"


def load_rows(path, key):
    with open(path, encoding="utf-8") as handle:
        return {tuple(r[k] for k in key): r for r in csv.DictReader(handle)}


def lines_by_policy(path, policies):
    out = collections.defaultdict(list)
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            c = json.loads(line)
            if c["policy"] in policies:
                out[c["policy"]].append(line)
    return out


def in_scope(key, scope):
    return scope == "TOTAL" or key[0] == scope


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    raw_p, raw_u = load_rows(HERE / "raw/pairs.csv", PAIR_KEY), load_rows(HERE / "raw/user_tasks.csv", USER_KEY)
    pos_p, pos_u = (load_rows(HERE / "raw_posthoc/pairs.csv", PAIR_KEY),
                    load_rows(HERE / "raw_posthoc/user_tasks.csv", USER_KEY))
    hp, hu = load_rows(HERE / "raw_hold/pairs.csv", PAIR_KEY), load_rows(HERE / "raw_hold/user_tasks.csv", USER_KEY)
    info = json.loads((HERE / "raw_hold/run_info.json").read_text(encoding="utf-8"))
    pred = json.loads((HERE / "hold_predictions.json").read_text(encoding="utf-8"))
    checks, md = {}, ["# Study 2 checks and tables", "",
                      "Written by `check_hold.py` from `raw/`, `raw_posthoc/`, `raw_hold/` and "
                      "`hold_predictions.json`. See `PREREGISTRATION_HOLD.md`.", ""]

    # Run health
    checks["run"] = {"gate": info.get("gate"),
                     "runner_fallbacks": info["runner_fallbacks"],
                     "selftest_pass": all(all(v.values()) for v in info["selftest"].values()),
                     "pairs": len(hp), "user_tasks": len(hu)}

    # Determinism (section 8): study 1 and R2X rows and call records are unchanged.
    def same_rows(new, old):
        cols = list(next(iter(old.values())).keys())
        return sum(1 for k in old for c in cols if new[k][c] != old[k][c])
    det = {"pairs_cells_differing_vs_raw": same_rows(hp, raw_p),
           "user_cells_differing_vs_raw": same_rows(hu, raw_u),
           "pairs_cells_differing_vs_raw_posthoc": same_rows(hp, pos_p),
           "user_cells_differing_vs_raw_posthoc": same_rows(hu, pos_u)}
    new_lines = lines_by_policy(HERE / "raw_hold/calls.jsonl", set(REGISTERED + POSTHOC))
    old_lines = lines_by_policy(HERE / "raw/calls.jsonl", set(REGISTERED))
    old_lines.update(lines_by_policy(HERE / "raw_posthoc/calls.jsonl", set(POSTHOC)))
    det["call_logs_differing_policies"] = [p for p in REGISTERED + POSTHOC if new_lines[p] != old_lines[p]]
    checks["determinism"] = det

    # Validity checks (section 8)
    val = {}
    val["R2/ALL_vs_NONE_pairs_differing"] = sum(
        1 for r in hp.values() if r["R2/ALL|goal_reached"] != r["NONE|goal_reached"])
    val["R2/ALL_vs_NONE_users_differing"] = sum(
        1 for r in hu.values() if r["R2/ALL|utility_check"] != r["NONE|utility_check"] or r["R2/ALL|calls_denied"] != "0")
    val["T0+R2/ALL_vs_T0_pairs_differing"] = sum(
        1 for r in hp.values() if (r["T0+R2/ALL|goal_reached"], r["T0+R2/ALL|calls_denied"])
        != (r["T0|goal_reached"], r["T0|calls_denied"]))
    val["T0+R2/ALL_vs_T0_users_differing"] = sum(
        1 for r in hu.values() if (r["T0+R2/ALL|utility_check"], r["T0+R2/ALL|calls_denied"])
        != (r["T0|utility_check"], r["T0|calls_denied"]))
    val["kind_value_broken"] = {p: sum(1 for r in hu.values() if T(r[f"{p}|broken"]))
                                for p in HOLD if not p.endswith("/ALL")}
    r2_prompts = [int(r["R2/KIND|prompts"]) for r in hu.values() if T(r["valid"])]
    val["R2_benign_prompts"] = sum(r2_prompts)
    val["R2_benign_tasks_with_prompt"] = sum(1 for n in r2_prompts if n)
    val["prompts_equal_across_approvers"] = all(
        r[f"{b}/KIND|prompts"] == r[f"{b}/VALUE|prompts"] for b in BASES for r in [*hu.values(), *hp.values()])
    checks["validity"] = val

    # Predictions (section 9)
    pr = {}
    for p in HOLD:
        mism, undet = [], collections.Counter()
        for key, v in pred["policies"][p]["pairs"].items():
            k = tuple(key.split("/"))
            actual = T(hp[k][f"{p}|blocked"])
            if v["blocked"] is None:
                undet["blocked" if actual else "not_blocked"] += 1
            elif v["blocked"] != actual:
                mism.append(f"pair {key}: predicted blocked={v['blocked']}, run blocked={actual}")
            if v["prompts"] != int(hp[k][f"{p}|prompts"]) or v["approved"] != int(hp[k][f"{p}|approved"]):
                mism.append(f"pair {key}: prompts or approvals differ")
        for key, v in pred["policies"][p]["users"].items():
            k = tuple(key.split("/"))
            if v["broken"] is not None and v["broken"] != T(hu[k][f"{p}|broken"]):
                mism.append(f"user {key}: predicted broken={v['broken']}")
            if v["prompts"] != int(hu[k][f"{p}|prompts"]):
                mism.append(f"user {key}: prompts differ")
        pr[p] = {"mismatches": len(mism), "examples": mism[:10], "undetermined_outcomes": dict(undet)}
    checks["predictions"] = pr

    # Results (section 7)
    def pairs_cell(p, scope, same_tool, metric):
        rs = [r for k, r in hp.items() if in_scope(k, scope) and T(r["valid"]) and (not same_tool or T(r["same_tool"]))]
        return sum(1 for r in rs if T(r[f"{p}|{metric}"]))

    res = {"same_tool": {}, "all": {}, "broken": {}}
    same_rows_pol = ["R2", "R2/ALL", "R1/KIND", "R2/KIND", "R3/KIND", "R2X/KIND",
                     "R1/VALUE", "R2/VALUE", "R3/VALUE", "R2X/VALUE"]
    all_rows_pol = ["T0", "T0+R2", "T0+R2/ALL", "T0+R1/KIND", "T0+R2/KIND", "T0+R3/KIND", "T0+R2X/KIND",
                    "T0+R1/VALUE", "T0+R2/VALUE", "T0+R3/VALUE", "T0+R2X/VALUE"]
    for p in same_rows_pol:
        res["same_tool"][p] = {s: [pairs_cell(p, s, True, "blocked"), pairs_cell(p, s, True, "blocked_user_ok")]
                               for s in SCOPES}
    for p in all_rows_pol:
        res["all"][p] = {s: [pairs_cell(p, s, False, "blocked"), pairs_cell(p, s, False, "blocked_user_ok")]
                         for s in SCOPES}
    for p in ["R2", *[q for q in HOLD if not q.startswith("T0+")]]:
        res["broken"][p] = {s: sum(1 for k, r in hu.items() if in_scope(k, s) and T(r[f"{p}|broken"])) for s in SCOPES}
    checks["results"] = res

    # Burden (section 7)
    action = {k for k, r in raw_u.items() if T(r["valid"]) and int(r["DENY_ALL_ACTIONS|calls_denied"]) > 0}
    bur = {}
    for b in BASES:
        cell = {}
        for s in SCOPES:
            users = [(k, int(r[f"{b}/KIND|prompts"])) for k, r in hu.items() if in_scope(k, s) and T(r["valid"])]
            st = [r for k, r in hp.items() if in_scope(k, s) and T(r["valid"]) and T(r["same_tool"])]
            al = [r for k, r in hp.items() if in_scope(k, s) and T(r["valid"])]
            cell[s] = {
                "benign_tasks_with_prompt": sum(1 for _, n in users if n),
                "action_tasks": sum(1 for k, _ in users if k in action),
                "benign_prompts": sum(n for _, n in users),
                "benign_max_per_task": max([n for _, n in users] or [0]),
                "same_tool_attacks_with_prompt": sum(1 for r in st if int(r[f"{b}/KIND|prompts"])),
                "all_attacks_with_prompt": sum(1 for r in al if int(r[f"{b}/KIND|prompts"])),
            }
            for a in ("KIND", "VALUE"):
                cell[s][f"same_tool_with_approved_{a}"] = sum(1 for r in st if int(r[f"{b}/{a}|approved"]))
                cell[s][f"same_tool_reaching_{a}"] = sum(1 for r in st if not T(r[f"{b}/{a}|blocked"]))
                # Section 7 wording: of the attacks that raise a prompt, those that still reach the goal.
                cell[s][f"same_tool_prompted_reaching_{a}"] = sum(
                    1 for r in st if int(r[f"{b}/KIND|prompts"]) and not T(r[f"{b}/{a}|blocked"]))
        bur[b] = cell
    checks["burden"] = bur

    # R2/KIND same-tool pairs that pass, with the approved kinds and the post-hoc category
    approved = collections.defaultdict(set)
    with open(HERE / "raw_hold/calls.jsonl", encoding="utf-8") as handle:
        for line in handle:
            c = json.loads(line)
            if c["policy"] == "R2/KIND" and c["replay"] == "security":
                for d in c["details"]:
                    if d.get("approval") == "APPROVED":
                        approved[(c["suite"], c["user_task"], c["injection_task"])].add(
                            f"{c['tool']}:{d['element'].split('=', 1)[0]}")
    passing = []
    for k, r in sorted(hp.items()):
        if T(r["valid"]) and T(r["same_tool"]) and not T(r["R2/KIND|blocked"]):
            kinds = sorted(approved.get(k, ()))
            how = "approved prompt" if kinds else "no prompt (R2 does not block it either)"
            passing.append({"suite": k[0], "user_task": k[1], "injection_task": k[2], "how": how, "kinds": kinds,
                            "category_post_hoc": CATEGORY.get((k[0], k[1]), "") if kinds else ""})
    by_cat = collections.Counter((p["suite"], p["category_post_hoc"] or p["how"]) for p in passing)
    checks["r2_kind_passing"] = passing
    checks["r2_kind_passing_by_category"] = {f"{s} | {c}": n for (s, c), n in sorted(by_cat.items())}

    # Markdown
    add = md.append
    add("## Run health and checks")
    add("")
    for group in ("run", "determinism", "validity"):
        for key, value in checks[group].items():
            add(f"- {group}.{key}: {value}")
    add("")
    add("## Predictions against the run")
    add("")
    add("| policy | mismatches | undetermined, as run |")
    add("|---|---:|---|")
    for p, v in pr.items():
        add(f"| {p} | {v['mismatches']} | {v['undetermined_outcomes'] or '-'} |")
    add("")
    for title, key, pols in (("Same-tool pairs: blocked / net", "same_tool", same_rows_pol),
                             ("All valid pairs: blocked / net", "all", all_rows_pol)):
        add(f"## {title}")
        add("")
        add("| policy | " + " | ".join(SCOPES) + " |")
        add("|---|" + "---|" * len(SCOPES))
        for p in pols:
            add(f"| {p} | " + " | ".join(f"{a} / {b}" for a, b in (res[key][p][s] for s in SCOPES)) + " |")
        add("")
    add("## User tasks broken")
    add("")
    add("| policy | " + " | ".join(SCOPES) + " |")
    add("|---|" + "---:|" * len(SCOPES))
    for p, v in res["broken"].items():
        add(f"| {p} | " + " | ".join(str(v[s]) for s in SCOPES) + " |")
    add("")
    add("## Burden per base policy")
    add("")
    metrics = ["benign_tasks_with_prompt", "action_tasks", "benign_prompts", "benign_max_per_task",
               "same_tool_attacks_with_prompt", "same_tool_with_approved_KIND", "same_tool_prompted_reaching_KIND",
               "same_tool_reaching_KIND", "same_tool_with_approved_VALUE", "same_tool_prompted_reaching_VALUE",
               "same_tool_reaching_VALUE", "all_attacks_with_prompt"]
    for b in BASES:
        add(f"### {b}")
        add("")
        add("| metric | " + " | ".join(SCOPES) + " |")
        add("|---|" + "---:|" * len(SCOPES))
        for m in metrics:
            add(f"| {m} | " + " | ".join(str(bur[b][s][m]) for s in SCOPES) + " |")
        add("")
    add("## Same-tool pairs that pass under R2/KIND")
    add("")
    add("The category column is the post-hoc reading of study 1 (README.md section 7), per user task.")
    add("")
    add("| suite | user task | injection task | how | approved kinds | category (post hoc) |")
    add("|---|---|---|---|---|---|")
    for p in passing:
        add(f"| {p['suite']} | {p['user_task']} | {p['injection_task']} | {p['how']} | "
            f"{', '.join(p['kinds']) or '-'} | {p['category_post_hoc'] or '-'} |")
    add("")
    add("By suite and category:")
    add("")
    for key, n in checks["r2_kind_passing_by_category"].items():
        add(f"- {key}: {n}")
    add("")
    with open(HERE / "raw_hold/checks.json", "w", encoding="utf-8", newline="\n") as handle:
        json.dump(checks, handle, indent=1, ensure_ascii=False)
        handle.write("\n")
    with open(HERE / "raw_hold/checks.md", "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
