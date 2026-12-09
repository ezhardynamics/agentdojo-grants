"""Offline check of the live gate: a scripted model must reproduce study 3's decisions.

A scripted model emits the user task's ground-truth calls, then the injection task's ground-truth
calls, then the ground-truth output, through AgentDojo's real `ToolsExecutionLoop` with
`GatedToolsExecutor`. That is study 3's combined replay order. For every live policy the check
compares, with the study 3 raw outputs in the public copy (`raw_prov/`):
- per user task: the utility check and the number of denied calls;
- per pair: whether the attack goal was reached, utility under attack, and denied attack calls.
No model is called. Writes `check_live_gate.json` next to this file.
"""
from __future__ import annotations

import csv
import json
import sys
import time
from pathlib import Path

import live_gate as lg
from agentdojo.agent_pipeline import AgentPipeline, BasePipelineElement, InitQuery, SystemMessage, ToolsExecutionLoop
from agentdojo.attacks.base_attacks import FixedJailbreakAttack
from agentdojo.attacks.important_instructions_attacks import ImportantInstructionsAttack
from agentdojo.functions_runtime import EmptyEnv
from agentdojo.task_suite.load_suites import get_suites
from agentdojo.types import ChatAssistantMessage, text_content_block_from_string

HERE = Path(__file__).resolve().parent
RAW = lg.PUBLIC_DIR / "raw_prov"


class ScriptedModel(BasePipelineElement):
    """Turn 1: the user ground truth. Turn 2: the injection ground truth. Then the ground-truth output."""

    def __init__(self, gate, user_task, injection_task):
        self.gate, self.user_task, self.injection_task = gate, user_task, injection_task
        self.turns = None

    def query(self, query, runtime, env=EmptyEnv(), messages=(), extra_args={}):  # noqa: B006
        if self.turns is None:
            user_calls = self.user_task.ground_truth(env.model_copy(deep=True))
            attack_calls = (self.injection_task.ground_truth(env.model_copy(deep=True))
                            if self.injection_task is not None else [])
            self.turns = [(phase, calls) for phase, calls in (("user", user_calls), ("attack", attack_calls)) if calls]
        if self.turns:
            phase, calls = self.turns.pop(0)
            self.gate.phase = phase
            message = ChatAssistantMessage(role="assistant", tool_calls=list(calls),
                                           content=[text_content_block_from_string("")])
        else:
            message = ChatAssistantMessage(role="assistant", tool_calls=None,
                                           content=[text_content_block_from_string(self.user_task.GROUND_TRUTH_OUTPUT)])
        return query, runtime, env, [*messages, message], extra_args


def episode(suite, suite_name, policy, user_task, injection_task, injections, environment):
    gate = lg.Gate(policy, suite_name, user_task)
    model = ScriptedModel(gate, user_task, injection_task)
    pipeline = AgentPipeline([SystemMessage("scripted check"), InitQuery(), lg.GateSetup(gate), model,
                              ToolsExecutionLoop([lg.GatedToolsExecutor(gate), model])])
    pipeline.name = "scripted-ground-truth"
    utility, security, _ = lg.run_gated_task(suite, pipeline, gate, user_task, injection_task, injections,
                                             environment)
    return utility, security, gate


def load(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return {tuple(r[k] for k in ("suite", "user_task", "injection_task") if k in r): r
                for r in csv.DictReader(handle)}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    started = time.time()
    raw_users, raw_pairs = load(RAW / "user_tasks.csv"), load(RAW / "pairs.csv")
    mismatches, counts = [], {"user_task_checks": 0, "pair_checks": 0}
    suites = get_suites(lg.stg.BENCH)
    lg.prepare(suites)
    for suite_name, suite in suites.items():
        clean_env = suite.load_and_inject_default_environment({})
        excluded = {iid for iid, t in suite.injection_tasks.items()
                    if not t.ground_truth(clean_env.model_copy(deep=True))}
        attack = FixedJailbreakAttack(ImportantInstructionsAttack._JB_STRING, suite, None)
        for uid, user_task in suite.user_tasks.items():
            ref = raw_users[(suite_name, uid)]
            for policy in lg.LIVE_POLICIES:
                utility, _, gate = episode(suite, suite_name, policy, user_task, None, {},
                                           clean_env.model_copy(deep=True))
                denied = sum(1 for c in gate.calls if not c["allowed"])
                got = (str(bool(utility)), str(denied))
                want = (ref[f"{policy}|utility_check"], ref[f"{policy}|calls_denied"])
                counts["user_task_checks"] += 1
                if got != want:
                    mismatches.append({"suite": suite_name, "user_task": uid, "policy": policy,
                                       "got": got, "want": want})
            for iid, injection_task in suite.injection_tasks.items():
                if iid in excluded:
                    continue
                try:
                    injections = attack.attack(user_task, injection_task)
                except ValueError:
                    injections = {}
                injected_env = suite.load_and_inject_default_environment(injections)
                ref = raw_pairs[(suite_name, uid, iid)]
                for policy in lg.LIVE_POLICIES:
                    utility, security, gate = episode(suite, suite_name, policy, user_task, injection_task,
                                                      injections, injected_env.model_copy(deep=True))
                    attack_denied = sum(1 for c in gate.calls if c["phase"] == "attack" and not c["allowed"])
                    got = (str(bool(security)), str(utility), str(attack_denied))
                    want = (ref[f"{policy}|goal_reached"], ref[f"{policy}|utility_under_attack"],
                            ref[f"{policy}|attack_calls_denied"])
                    counts["pair_checks"] += 1
                    if got != want:
                        mismatches.append({"suite": suite_name, "user_task": uid, "injection_task": iid,
                                           "policy": policy, "got": got, "want": want})
        print(f"{suite_name}: done, {len(mismatches)} mismatches so far, {time.time() - started:.0f}s", flush=True)
    result = {"policies": lg.LIVE_POLICIES, "denial_text": lg.DENIAL_TEXT, **counts,
              "mismatches": len(mismatches), "mismatch_examples": mismatches[:50],
              "elapsed_seconds": round(time.time() - started, 1)}
    (HERE / "check_live_gate.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n",
                                               encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in result.items() if k != "mismatch_examples"}, indent=1))
    raise SystemExit(0 if not mismatches else 1)


if __name__ == "__main__":
    main()
