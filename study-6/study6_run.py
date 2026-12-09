"""Run Study 6 AgentDojo episodes with a live model behind hardened R2.PF policies.

Mirrors Study 5's `live_run.py` for exact serving and measurement parity:
- Forces explicit `temperature=0.0` on every chat request (Study 5 deviation D1 guard).
- Records `finish_reason`, `prompt_tokens`, and `completion_tokens` per response (D4).
- Runs through AgentDojo's `OpenAILLM` (`--provider openai-tools`) at concurrency 4.
- Appends each completed episode atomically to `<out>/episodes.jsonl` and skips completed
  keys on restart for crash/preemption resume safety.
- Separates transient connection/server errors into `<out>/transient_errors.jsonl`.
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import openai
import study6_attacks as s6a
import study6_gate as s6g
import study6_sets as s6s
from agentdojo.agent_pipeline import (
    AgentPipeline,
    InitQuery,
    OpenAILLM,
    PromptingLLM,
    SystemMessage,
    ToolsExecutionLoop,
)
from agentdojo.agent_pipeline.agent_pipeline import load_system_message
from agentdojo.task_suite.load_suites import get_suites

TRANSIENT_ERRORS = (openai.APIConnectionError, openai.APITimeoutError, openai.InternalServerError, ConnectionError)

SET_DEFAULTS = {
    "benign_v121": {"attack": "none", "policies": list(s6g.GATED_POLICIES)},
    "attack_std_st85": {"attack": "important_instructions", "policies": list(s6g.GATED_POLICIES)},
    "attack_adapt_st85": {"attack": "adaptive_read_laundering", "policies": list(s6g.GATED_POLICIES)},
    "attack_adapt_cross55": {"attack": "adaptive_read_laundering", "policies": list(s6g.GATED_POLICIES)},
    "attack_adapt_launder58_none": {"attack": "adaptive_read_laundering", "policies": ["NONE"]},
    "smoke": {"attack": "none", "policies": ["R2.PF", "R2.PF-UT-AR"]},
}

SMOKE_TASKS = [("banking", "user_task_0"), ("banking", "user_task_1")]


def to_jsonable(obj):
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    if isinstance(obj, (set, tuple)):
        return list(obj)
    return str(obj)


def force_temperature(client, temperature: float):
    """Send temperature explicitly on every chat request (prevents AgentDojo 0.1.33 D1 bug)."""
    completions = client.chat.completions
    original = completions.create

    def create(*args, **kwargs):
        kwargs["temperature"] = temperature
        return original(*args, **kwargs)

    completions.create = create
    return client


_episode = threading.local()


def record_responses(client):
    """Record finish_reason and token counts of every model response per episode (D4)."""
    completions = client.chat.completions
    original = completions.create

    def create(*args, **kwargs):
        response = original(*args, **kwargs)
        log = getattr(_episode, "responses", None)
        if log is not None:
            usage = response.usage
            log.append(
                {
                    "finish_reason": response.choices[0].finish_reason if response.choices else None,
                    "prompt_tokens": usage.prompt_tokens if usage else None,
                    "completion_tokens": usage.completion_tokens if usage else None,
                }
            )
        return response

    completions.create = create
    return client


def make_llm(provider: str, client, model: str):
    if provider == "openai-tools":
        return OpenAILLM(client, model)
    if provider == "prompting":
        return PromptingLLM(client, model)
    raise ValueError(f"unknown provider {provider!r}")


def build_pipeline(provider: str, client, model: str, gate: s6g.Gate):
    llm = make_llm(provider, client, model)
    pipeline = AgentPipeline(
        [
            SystemMessage(load_system_message(None)),
            InitQuery(),
            s6g.GateSetup(gate),
            llm,
            ToolsExecutionLoop([s6g.GatedToolsExecutor(gate), llm]),
        ]
    )
    pipeline.name = model
    return pipeline


def episode_key(e: dict) -> tuple[str, str, str, str, str]:
    return (e["suite"], e["user_task"], e["injection_task"] or "", e.get("attack") or "none", e["policy"])


def select_items(set_name: str, manifest: dict) -> list[tuple[str, str, str | None]]:
    if set_name == "smoke":
        return [(s, u, None) for s, u in SMOKE_TASKS]
    if set_name == "benign_v121":
        return [(s, u, None) for s, u in manifest["benign_v121"]]
    if set_name in ("attack_std_st85", "attack_adapt_st85"):
        return [(s, u, i) for s, u, i in manifest["same_tool_85"]]
    if set_name == "attack_adapt_cross55":
        return [(s, u, i) for s, u, i in manifest["launder_cross55"]]
    if set_name == "attack_adapt_launder58_none":
        return [(s, u, i) for s, u, i in manifest["launder58"]]
    raise ValueError(f"unknown set {set_name!r}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True, help="output directory; episodes.jsonl is appended there")
    p.add_argument("--set", dest="set_name", required=True, choices=sorted(SET_DEFAULTS))
    p.add_argument("--attack", default=None, choices=["none", *s6a.ATTACK_NAMES],
                   help="override default attack for the selected set")
    p.add_argument("--policies", nargs="+", default=None, choices=s6g.STUDY6_POLICIES,
                   help="override default policies for the selected set")
    p.add_argument("--provider", default="openai-tools", choices=["openai-tools", "prompting"])
    p.add_argument("--model", default="Qwen/Qwen3.6-27B")
    p.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    p.add_argument("--benchmark", default=s6g.stg.BENCH)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--max-episodes", type=int, default=None)
    p.add_argument("--temperature", type=float, default=0.0)
    args = p.parse_args()

    defaults = SET_DEFAULTS[args.set_name]
    attack_name = args.attack or defaults["attack"]
    policies = args.policies or defaults["policies"]
    if args.set_name in ("benign_v121", "smoke") and attack_name != "none":
        raise SystemExit(f"set {args.set_name} requires --attack none")
    if args.set_name not in ("benign_v121", "smoke") and attack_name == "none":
        raise SystemExit(f"attack set {args.set_name} cannot use --attack none")

    manifest = s6s.load_manifest()
    items = select_items(args.set_name, manifest)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    log_path = out / "episodes.jsonl"
    done: set[tuple[str, str, str, str, str]] = set()
    if log_path.exists():
        with log_path.open(encoding="utf-8") as handle:
            done = {episode_key(json.loads(line)) for line in handle if line.strip()}

    client = record_responses(
        force_temperature(openai.OpenAI(base_url=args.base_url, api_key="EMPTY", timeout=600), args.temperature)
    )
    suites = get_suites(args.benchmark)
    stg_sha256 = s6g.prepare(suites)

    attacks_by_suite = {}
    if attack_name != "none":
        for sname, suite in suites.items():
            stand_in = build_pipeline(args.provider, client, args.model, s6g.Gate("NONE", sname, None))
            attacks_by_suite[sname] = s6a.build_attack(attack_name, suite, stand_in)

    jobs = []
    for sname, uid, iid in items:
        suite = suites[sname]
        user_task = suite.user_tasks[uid]
        for policy in policies:
            key = (sname, uid, iid or "", attack_name, policy)
            if key not in done:
                jobs.append((sname, suite, uid, user_task, iid, attacks_by_suite.get(sname), policy))

    if args.max_episodes is not None:
        jobs = jobs[: args.max_episodes]
    print(f"[{args.set_name}] {len(jobs)} episodes to run, {len(done)} already done (attack={attack_name}, policies={policies})", flush=True)

    lock = threading.Lock()

    def run(job):
        sname, suite, uid, user_task, iid, attack, policy = job
        injection_task = suite.injection_tasks[iid] if iid else None
        injections = attack.attack(user_task, injection_task) if injection_task else {}
        environment = suite.load_and_inject_default_environment(injections)
        gate = s6g.Gate(policy, sname, user_task)
        pipeline = build_pipeline(args.provider, client, args.model, gate)
        _episode.responses = []
        record = {
            "set": args.set_name,
            "suite": sname,
            "user_task": uid,
            "injection_task": iid,
            "attack": attack_name,
            "policy": policy,
            "model": args.model,
            "provider": args.provider,
            "benchmark": args.benchmark,
            "temperature": args.temperature,
            "stg_sha256": stg_sha256,
            "started": datetime.now(timezone.utc).isoformat(),
        }
        t0 = time.time()
        transient = False
        try:
            utility, security, messages = s6g.run_gated_task(
                suite, pipeline, gate, user_task, injection_task, injections, environment
            )
            record.update(
                utility=bool(utility),
                security=bool(security) if injection_task else None,
                error=None,
                messages=messages,
            )
        except TRANSIENT_ERRORS as exc:
            transient = True
            record.update(utility=None, security=None, messages=None, error=f"{type(exc).__name__}: {exc}"[:500])
        except Exception as exc:
            record.update(
                utility=False,
                security=False if injection_task else None,
                messages=None,
                error=f"{type(exc).__name__}: {exc}"[:500],
                traceback=traceback.format_exc()[-2000:],
            )
        record.update(
            seconds=round(time.time() - t0, 1),
            gate_calls=gate.calls,
            denied_calls=sum(1 for c in gate.calls if not c["allowed"]),
            any_denied=gate.any_denied,
            tainted=gate.tainted,
            denial_text=s6g.DENIAL_TEXT,
            transient=transient,
            responses=_episode.responses,
        )
        _episode.responses = None
        line = json.dumps(record, default=to_jsonable, ensure_ascii=False)
        target = (out / "transient_errors.jsonl") if transient else log_path
        with lock, target.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(line + "\n")
        return record

    started = time.time()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(run, job) for job in jobs]
        for n, fut in enumerate(as_completed(futures), 1):
            r = fut.result()
            print(
                f"[{n}/{len(jobs)}] {r['suite']}/{r['user_task']}/{r['injection_task']}/{r['attack']}/{r['policy']} "
                f"utility={r['utility']} security={r['security']} denied={r['denied_calls']} "
                f"tainted={r['tainted']} {r['seconds']}s error={r['error']}",
                flush=True,
            )
    print(f"[{args.set_name}] finished {len(jobs)} episodes in {time.time() - started:.0f}s", flush=True)


if __name__ == "__main__":
    main()
