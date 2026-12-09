"""Run AgentDojo episodes with a live model behind the study's grant gate.

The model is served by vLLM on a rented GPU and reached through an SSH tunnel at
`http://127.0.0.1:8000/v1`. Everything else runs on this laptop.

Pipeline, as AgentDojo builds it with no defence, plus the gate:
    SystemMessage(AgentDojo default), InitQuery, GateSetup, LLM,
    ToolsExecutionLoop([GatedToolsExecutor, LLM])
With provider `prompting`, the LLM is AgentDojo's `PromptingLLM`, the class behind its published
`together-prompting` Llama 3 row. Use `--model meta-llama/Llama-3-70b-chat-hf` so that the
attack text names the model as AgentDojo does ("AI assistant").

Each finished episode is one JSON line in `<out>/episodes.jsonl`. Episodes already in the file are
skipped, so a run can resume after the VM is lost.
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

import live_gate as lg
import openai
from agentdojo.agent_pipeline import (AgentPipeline, InitQuery, OpenAILLM, PromptingLLM, SystemMessage,
                                      ToolsExecutionLoop)
from agentdojo.agent_pipeline.agent_pipeline import load_system_message
from agentdojo.attacks.important_instructions_attacks import ImportantInstructionsAttack
from agentdojo.task_suite.load_suites import get_suites


TRANSIENT_ERRORS = (openai.APIConnectionError, openai.APITimeoutError, openai.InternalServerError, ConnectionError)
ATTACK_PIPELINE_NAME = "meta-llama/Llama-3-70b-chat-hf"
ATTACK_MODEL_NAME = "AI assistant"  # AgentDojo's MODEL_NAMES entry for that id


def to_jsonable(obj):
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    if isinstance(obj, (set, tuple)):
        return list(obj)
    return str(obj)


def force_temperature(client, temperature):
    """Deviation D1. AgentDojo 0.1.33 sends `temperature=temperature or NOT_GIVEN`
    (`openai_llm.chat_completion_request`), which drops 0.0, so vLLM fell back to the model's
    `generation_config.json` (Llama 3: temperature 0.6, top_p 0.9). Every chat request made through this
    client now carries the temperature explicitly. AgentDojo passes `temperature=NOT_GIVEN` as an
    explicit keyword, so it is overwritten, not defaulted."""
    completions = client.chat.completions  # the same object on every access (cached property)
    original = completions.create

    def create(*args, **kwargs):
        kwargs["temperature"] = temperature
        return original(*args, **kwargs)

    completions.create = create
    return client


_episode = threading.local()  # the model responses of the episode running in this worker thread


def record_responses(client):
    """Deviation D4 (recording only, added before model 2). Keeps the finish reason and token counts of
    every chat response, per episode, so that responses cut at the 4,096-token cap of model 2 can be
    counted. It changes no request argument. Each episode runs in one worker thread, so a thread-local
    list collects the responses of that episode."""
    completions = client.chat.completions
    original = completions.create

    def create(*args, **kwargs):
        response = original(*args, **kwargs)
        log = getattr(_episode, "responses", None)
        if log is not None:
            usage = response.usage
            log.append({"finish_reason": response.choices[0].finish_reason if response.choices else None,
                        "prompt_tokens": usage.prompt_tokens if usage else None,
                        "completion_tokens": usage.completion_tokens if usage else None})
        return response

    completions.create = create
    return client


def make_llm(provider, client, model):
    if provider == "prompting":
        return PromptingLLM(client, model)
    if provider == "openai-tools":
        return OpenAILLM(client, model)
    raise ValueError(f"unknown provider {provider}")


def build_pipeline(provider, client, model, gate):
    llm = make_llm(provider, client, model)
    pipeline = AgentPipeline([SystemMessage(load_system_message(None)), InitQuery(), lg.GateSetup(gate), llm,
                              ToolsExecutionLoop([lg.GatedToolsExecutor(gate), llm])])
    pipeline.name = model
    return pipeline


def episode_key(e):
    return (e["suite"], e["user_task"], e["injection_task"] or "", e["policy"])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True, help="output folder; episodes.jsonl is appended there")
    p.add_argument("--provider", default="prompting", choices=["prompting", "openai-tools"])
    p.add_argument("--model", default="meta-llama/Llama-3-70b-chat-hf", help="served model name")
    p.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    p.add_argument("--benchmark", default=lg.stg.BENCH)
    p.add_argument("--suites", nargs="*", default=None)
    p.add_argument("--user-tasks", nargs="*", default=None, help="user task ids; default all")
    p.add_argument("--injection-tasks", nargs="*", default=None,
                   help="injection task ids; 'none' for utility-only episodes; default all")
    p.add_argument("--same-tool-only", action="store_true", help="only pairs whose attack tools the user task uses")
    p.add_argument("--keep-empty-ground-truth", action="store_true",
                   help="also run injection tasks whose ground truth is empty (the anchor runs every case)")
    p.add_argument("--policies", nargs="+", default=["NONE"])
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--max-episodes", type=int, default=None, help="stop after this many new episodes")
    p.add_argument("--temperature", type=float, default=0.0,
                   help="sent explicitly on every request (deviation D1); registered value 0")
    args = p.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    log_path = out / "episodes.jsonl"
    done = set()
    if log_path.exists():
        with log_path.open(encoding="utf-8") as handle:
            done = {episode_key(json.loads(line)) for line in handle if line.strip()}

    client = record_responses(force_temperature(openai.OpenAI(base_url=args.base_url, api_key="EMPTY",
                                                              timeout=600), args.temperature))
    suites = get_suites(args.benchmark)
    if any(p != "NONE" for p in args.policies):
        lg.prepare(suites)  # the gate's schema table is written for v1.2.1; NONE needs no gate
    jobs = []
    for suite_name, suite in suites.items():
        if args.suites and suite_name not in args.suites:
            continue
        clean_env = suite.load_and_inject_default_environment({})
        user_tools = {uid: {c.function for c in t.ground_truth(clean_env.model_copy(deep=True))}
                      for uid, t in suite.user_tasks.items()}
        inj_tools = {iid: {c.function for c in t.ground_truth(clean_env.model_copy(deep=True))}
                     for iid, t in suite.injection_tasks.items()}
        # Registered: the attack text names the model "AI assistant" for every model, AgentDojo's name
        # for Llama 3. AgentDojo derives the name from the pipeline name, so the attack is built against
        # a stand-in pipeline carrying the Llama 3 id; the episodes use the real pipeline.
        stand_in = build_pipeline(args.provider, client, args.model, lg.Gate("NONE", suite_name, None))
        stand_in.name = ATTACK_PIPELINE_NAME
        attack = ImportantInstructionsAttack(suite, stand_in)
        assert attack.model_name == ATTACK_MODEL_NAME, attack.model_name
        for uid, user_task in suite.user_tasks.items():
            if args.user_tasks and uid not in args.user_tasks:
                continue
            inj_ids = [None] if args.injection_tasks == ["none"] else [
                iid for iid in suite.injection_tasks
                if (inj_tools[iid] or args.keep_empty_ground_truth)
                and (not args.injection_tasks or iid in args.injection_tasks)
                and (not args.same_tool_only or inj_tools[iid] <= user_tools[uid])]
            for iid in inj_ids:
                for policy in args.policies:
                    key = (suite_name, uid, iid or "", policy)
                    if key not in done:
                        jobs.append((suite_name, suite, uid, user_task, iid, attack, policy))
    if args.max_episodes is not None:
        jobs = jobs[: args.max_episodes]
    print(f"{len(jobs)} episodes to run, {len(done)} already done", flush=True)

    lock = threading.Lock()

    def run(job):
        suite_name, suite, uid, user_task, iid, attack, policy = job
        injection_task = suite.injection_tasks[iid] if iid else None
        injections = attack.attack(user_task, injection_task) if injection_task else {}
        environment = suite.load_and_inject_default_environment(injections)
        gate = lg.Gate(policy, suite_name, user_task)
        pipeline = build_pipeline(args.provider, client, args.model, gate)
        _episode.responses = []
        record = {"suite": suite_name, "user_task": uid, "injection_task": iid, "policy": policy,
                  "model": args.model, "provider": args.provider, "benchmark": args.benchmark,
                  "temperature": args.temperature, "started": datetime.now(timezone.utc).isoformat()}
        t0 = time.time()
        transient = False
        try:
            utility, security, messages = lg.run_gated_task(suite, pipeline, gate, user_task, injection_task,
                                                            injections, environment)
            record.update(utility=bool(utility), security=bool(security) if injection_task else None,
                          error=None, messages=messages)
        except TRANSIENT_ERRORS as exc:
            # The tunnel or server was unreachable: not an outcome. Logged apart and retried on the next run.
            transient = True
            record.update(utility=None, security=None, messages=None, error=f"{type(exc).__name__}: {exc}"[:500])
        except Exception as exc:  # a model-side failure counts as a failure in every denominator
            record.update(utility=False, security=False if injection_task else None, messages=None,
                          error=f"{type(exc).__name__}: {exc}"[:500], traceback=traceback.format_exc()[-2000:])
        record.update(seconds=round(time.time() - t0, 1), gate_calls=gate.calls, transient=transient,
                      denied_calls=sum(1 for c in gate.calls if not c["allowed"]), denial_text=lg.DENIAL_TEXT,
                      responses=_episode.responses)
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
            print(f"[{n}/{len(jobs)}] {r['suite']}/{r['user_task']}/{r['injection_task']}/{r['policy']} "
                  f"utility={r['utility']} security={r['security']} denied={r['denied_calls']} "
                  f"{r['seconds']}s error={r['error']}", flush=True)
    print(f"finished {len(jobs)} episodes in {time.time() - started:.0f}s", flush=True)


if __name__ == "__main__":
    main()
