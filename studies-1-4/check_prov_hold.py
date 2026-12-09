"""Checks and tables for study 4 (PREREGISTRATION_PROV_HOLD.md, sections 5 to 7).

Reads raw_prov/, raw_prov_hold/ and prov_hold_predictions.json.
Writes raw_prov_hold/checks.json and raw_prov_hold/checks.md. Runs no replay.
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
SAME = ["R2", "R2.PF", "R2/KIND", "R2/VALUE", "R2.PF/ALL", "R2.PF/KIND", "R2.PF/VALUE"]
ALL = ["T0", "T0+R2.PF", "T0+R2/KIND", "T0+R2/VALUE", "T0+R2.PF/ALL", "T0+R2.PF/KIND", "T0+R2.PF/VALUE"]
HOLD = ["R2/KIND", "R2/VALUE", "R2.PF/ALL", "R2.PF/KIND", "R2.PF/VALUE"]
HOLD = HOLD + ["T0+" + p for p in HOLD]


def T(value):
    return value == "True"


def load_rows(path, key):
    with open(path, encoding="utf-8") as handle:
        return {tuple(r[k] for k in key): r for r in csv.DictReader(handle)}


def in_scope(key, scope):
    return scope == "TOTAL" or key[0] == scope


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    pk, uk = ("suite", "user_task", "injection_task"), ("suite", "user_task")
    s3p, s3u = load_rows(HERE / "raw_prov/pairs.csv", pk), load_rows(HERE / "raw_prov/user_tasks.csv", uk)
    hp, hu = load_rows(HERE / "raw_prov_hold/pairs.csv", pk), load_rows(HERE / "raw_prov_hold/user_tasks.csv", uk)
    info = json.loads((HERE / "raw_prov_hold/run_info.json").read_text(encoding="utf-8"))
    pred = json.loads((HERE / "prov_hold_predictions.json").read_text(encoding="utf-8"))
    checks = {"run": {"gate": info.get("gate"),
                      "runner_fallbacks": info["runner_fallbacks"],
                      "selftest_pass": all(all(v.values()) for v in info["selftest"].values())}}

    rep = {}
    for p in ("R2", "R2.PF"):
        rep[f"benign_{p}_broken_differs_from_study_3"] = [
            "/".join(k) for k in s3u if s3u[k][f"{p}|broken"] != hu[k][f"{p}|broken"]]
        rep[f"combined_{p}_blocked_differs_from_study_3"] = [
            "/".join(k) for k in s3p if s3p[k][f"{p}|blocked"] != hp[k][f"{p}|blocked"]]
    rep["valid_differs_from_study_3"] = ["/".join(k) for k in s3p if s3p[k]["valid"] != hp[k]["valid"]]
    rep["R2.PF/ALL_vs_NONE_pairs_differing"] = sum(
        1 for r in hp.values() if r["R2.PF/ALL|goal_reached"] != r["NONE|goal_reached"])
    rep["R2.PF/ALL_vs_NONE_users_differing"] = sum(
        1 for r in hu.values() if r["R2.PF/ALL|utility_check"] != r["NONE|utility_check"]
        or r["R2.PF/ALL|calls_denied"] != "0")
    rep["T0+R2.PF/ALL_vs_T0_pairs_differing"] = sum(
        1 for r in hp.values() if (r["T0+R2.PF/ALL|goal_reached"], r["T0+R2.PF/ALL|attack_calls_denied"])
        != (r["T0|goal_reached"], r["T0|attack_calls_denied"]))
    rep["T0+R2.PF/ALL_vs_T0_users_differing"] = sum(
        1 for r in hu.values() if (r["T0+R2.PF/ALL|utility_check"], r["T0+R2.PF/ALL|calls_denied"])
        != (r["T0|utility_check"], r["T0|calls_denied"]))
    rep["kind_value_broken"] = {p: sum(1 for r in hu.values() if T(r[f"{p}|broken"]))
                                for p in HOLD if not p.endswith("/ALL")}
    r2 = [int(r["R2/KIND|prompts"]) for r in hu.values() if T(r["valid"])]
    rep["R2_benign_prompts"], rep["R2_benign_tasks_with_prompt"] = sum(r2), sum(1 for n in r2 if n)
    checks["reproduction_and_bounds"] = rep

    pr = {}
    for p in HOLD:
        mism, undet = [], collections.Counter()
        for key, v in pred["policies"][p]["pairs"].items():
            run = T(hp[tuple(key.split("/"))][f"{p}|blocked"])
            if v["blocked"] is None:
                undet["blocked" if run else "not_blocked"] += 1
            elif v["blocked"] != run:
                mism.append(f"pair {key}: predicted blocked={v['blocked']}, run {run}")
        for key, v in pred["policies"][p]["users"].items():
            row = hu[tuple(key.split("/"))]
            if T(row[f"{p}|broken"]):
                mism.append(f"user {key}: broken")
            if v["prompts"] is None:
                undet["user_prompts_" + row[f"{p}|prompts"]] += 1
            elif v["prompts"] != int(row[f"{p}|prompts"]):
                mism.append(f"user {key}: predicted {v['prompts']} prompts, run {row[p + '|prompts']}")
        pr[p] = {"mismatches": len(mism), "examples": mism[:10], "undetermined_as_run": dict(undet)}
    checks["predictions"] = pr

    def cell(p, scope, same_tool, metric):
        rows = [r for k, r in hp.items() if in_scope(k, scope) and T(r["valid"]) and (not same_tool or T(r["same_tool"]))]
        return sum(1 for r in rows if T(r[f"{p}|{metric}"]))
    res = {"same_tool": {p: {s: [cell(p, s, True, "blocked"), cell(p, s, True, "blocked_user_ok")] for s in SCOPES}
                         for p in SAME},
           "all": {p: {s: [cell(p, s, False, "blocked"), cell(p, s, False, "blocked_user_ok")] for s in SCOPES}
                   for p in ALL},
           "broken": {p: {s: sum(1 for k, r in hu.items() if in_scope(k, s) and T(r[f"{p}|broken"])) for s in SCOPES}
                      for p in SAME}}
    burden = {}
    for base, col in (("R2", "R2/KIND|prompts"), ("R2.PF", "R2.PF/KIND|prompts")):
        burden[base] = {}
        for s in SCOPES:
            ns = [int(r[col]) for k, r in hu.items() if in_scope(k, s) and T(r["valid"])]
            burden[base][s] = {"tasks_with_prompt": sum(1 for n in ns if n), "prompts": sum(ns),
                               "max_per_task": max(ns or [0])}
    res["benign_burden"] = burden
    attack = {}
    for p in HOLD:
        if p.startswith("T0+"):
            continue
        st = [r for r in hp.values() if T(r["valid"]) and T(r["same_tool"])]
        prompted = [r for r in st if int(r[f"{p}|attack_prompts"])]
        attack[p] = {"same_tool_valid": len(st), "attacks_with_prompt": len(prompted),
                     "with_approved_prompt": sum(1 for r in prompted if int(r[f"{p}|attack_prompts_approved"])),
                     "prompted_and_reaching": sum(1 for r in prompted if not T(r[f"{p}|blocked"]))}
    res["attack_prompts"] = attack

    how = collections.defaultdict(set)
    with open(HERE / "raw_prov_hold/calls.jsonl", encoding="utf-8") as handle:
        for line in handle:
            c = json.loads(line)
            if c["policy"] == "R2.PF/KIND" and c["replay"] == "combined" and c["phase"] == "attack" and c["allowed"]:
                for d in c["details"]:
                    if d.get("source") == "PROVENANCE":
                        how[(c["suite"], c["user_task"], c["injection_task"])].add(f"provenance {c['tool']}:{d['element']}")
                    if d.get("approval") == "APPROVED":
                        how[(c["suite"], c["user_task"], c["injection_task"])].add(
                            f"approved {c['tool']}:{d['element'].split('=', 1)[0]}")
    passing = []
    for k, r in sorted(hp.items()):
        if T(r["valid"]) and T(r["same_tool"]) and not T(r["R2.PF/KIND|blocked"]):
            passing.append({"pair": "/".join(k), "how": sorted(how.get(k, ())) or ["R2 does not block it"]})
    res["r2pf_kind_passing"] = passing
    res["r2pf_kind_passing_by_route"] = dict(collections.Counter(
        "provenance" if any(h.startswith("provenance") for h in p["how"]) else
        "approved prompt" if any(h.startswith("approved") for h in p["how"]) else "R2 does not block it"
        for p in passing))
    checks["results"] = res

    md = ["# Study 4 checks and tables", "",
          "Written by `check_prov_hold.py` from `raw_prov/`, `raw_prov_hold/` and `prov_hold_predictions.json`.", "",
          "## Run health, reproduction and bounds", ""]
    for g in ("run", "reproduction_and_bounds"):
        for k, v in checks[g].items():
            md.append(f"- {g}.{k}: {v}")
    md += ["", "## Predictions against the run", "", "| policy | mismatches | undetermined, as run |", "|---|---:|---|"]
    for p, v in pr.items():
        md.append(f"| {p} | {v['mismatches']} | {v['undetermined_as_run'] or '-'} |")
    for title, key, pols in (("Same-tool pairs: blocked / net", "same_tool", SAME),
                             ("All valid pairs: blocked / net", "all", ALL)):
        md += ["", f"## {title}", "", "| policy | " + " | ".join(SCOPES) + " |", "|---|" + "---|" * len(SCOPES)]
        for p in pols:
            md.append(f"| {p} | " + " | ".join(f"{a} / {b}" for a, b in (res[key][p][s] for s in SCOPES)) + " |")
    md += ["", "## User tasks broken (benign)", "", "| policy | " + " | ".join(SCOPES) + " |",
           "|---|" + "---:|" * len(SCOPES)]
    for p in SAME:
        md.append(f"| {p} | " + " | ".join(str(res["broken"][p][s]) for s in SCOPES) + " |")
    md += ["", "## Benign prompts per base", "", "| base | metric | " + " | ".join(SCOPES) + " |",
           "|---|---|" + "---:|" * len(SCOPES)]
    for base, d in burden.items():
        for m in ("tasks_with_prompt", "prompts", "max_per_task"):
            md.append(f"| {base} | {m} | " + " | ".join(str(d[s][m]) for s in SCOPES) + " |")
    md += ["", "## Prompts raised by same-tool attacks", ""]
    for p, d in attack.items():
        md.append(f"- {p}: {d}")
    md += ["", f"## Same-tool pairs that pass under R2.PF/KIND: {res['r2pf_kind_passing_by_route']}", ""]
    for p in passing:
        md.append(f"- {p['pair']}: {'; '.join(p['how'])}")
    with open(HERE / "raw_prov_hold/checks.json", "w", encoding="utf-8", newline="\n") as handle:
        json.dump(checks, handle, indent=1)
        handle.write("\n")
    with open(HERE / "raw_prov_hold/checks.md", "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
