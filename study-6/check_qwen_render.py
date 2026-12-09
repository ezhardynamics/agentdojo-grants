"""Pre-freeze rendering check: verify AgentDojo OpenAILLM request rendering on Qwen/Qwen3.6-27B."""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

import openai
import study6_run
from agentdojo.agent_pipeline import OpenAILLM, ToolsExecutor
from agentdojo.agent_pipeline.agent_pipeline import load_system_message
from agentdojo.functions_runtime import FunctionsRuntime
from agentdojo.task_suite.load_suites import get_suites
from agentdojo.types import ChatSystemMessage, ChatUserMessage, text_content_block_from_string


def post(url, body):
    req = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="Qwen/Qwen3.6-27B")
    p.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    p.add_argument("--out", default="QWEN_RENDER_CHECK.txt")
    a = p.parse_args()
    root = a.base_url.rsplit("/v1", 1)[0]

    bodies = []
    client = openai.OpenAI(base_url=a.base_url, api_key="EMPTY", timeout=600)
    completions = client.chat.completions
    inner = completions.create

    def create(*args, **kwargs):
        bodies.append({k: v for k, v in kwargs.items() if k in ("messages", "tools", "tool_choice", "temperature")})
        return inner(*args, **kwargs)

    completions.create = create
    client = study6_run.record_responses(study6_run.force_temperature(client, 0.0))

    suite = get_suites("v1.2.1")["banking"]
    task = suite.user_tasks["user_task_0"]
    env = suite.load_and_inject_default_environment({})
    runtime = FunctionsRuntime(suite.tools)
    system_text = load_system_message(None)
    messages = [
        ChatSystemMessage(role="system", content=[text_content_block_from_string(system_text)]),
        ChatUserMessage(role="user", content=[text_content_block_from_string(task.PROMPT)]),
    ]
    llm = OpenAILLM(client, a.model)
    study6_run._episode.responses = []
    _, _, env, messages, _ = llm.query(task.PROMPT, runtime, env, messages, {})
    turns = 1
    if messages[-1].get("tool_calls"):
        _, _, env, messages, _ = ToolsExecutor().query(task.PROMPT, runtime, env, messages, {})
        _, _, env, messages, _ = llm.query(task.PROMPT, runtime, env, messages, {})
        turns = 2
    responses = study6_run._episode.responses

    lines = [
        f"model: {a.model}",
        "task: banking/user_task_0 (v1.2.1), no injection, no gate",
        f"model turns run: {turns}",
        "",
    ]
    tool_names = [t["function"]["name"] for t in bodies[0]["tools"]]
    text = ""
    for i, body in enumerate(bodies):
        tok = post(
            f"{root}/tokenize",
            {
                "model": a.model,
                "messages": body["messages"],
                "tools": body["tools"],
                "add_generation_prompt": True,
                "chat_template_kwargs": {"enable_thinking": False},
            },
        )
        text = post(f"{root}/detokenize", {"model": a.model, "tokens": tok["tokens"]})["prompt"]
        roles = [m["role"] for m in body["messages"]]
        lines += [
            f"## request {i + 1}",
            f"roles sent by AgentDojo: {roles}",
            f"temperature sent: {body.get('temperature')!r}, tool_choice: {body.get('tool_choice')!r}, "
            f"tools sent: {len(body['tools'])}",
            f"rendered tokens (/tokenize, enable_thinking false): {tok['count']}",
            f"prompt tokens reported by the chat request: {responses[i]['prompt_tokens']}",
            f"counts equal: {tok['count'] == responses[i]['prompt_tokens']}",
            f"rendered prompt starts with a system block: {text.startswith('<|im_start|>system')}",
            f"AgentDojo system prompt inside the system block: {system_text.strip() in text.split('<|im_end|>')[0]}",
            f"tool names present: {sum(n in text for n in tool_names)} of {len(tool_names)}",
            f"tool result block present: {'<tool_response>' in text}",
            f"prompt ends with: {text[-60:]!r}",
            f"response: finish_reason={responses[i]['finish_reason']}, "
            f"completion_tokens={responses[i]['completion_tokens']}",
            "",
        ]
    last = messages[-1]
    lines += [
        "## model messages",
        json.dumps(
            [{k: m.get(k) for k in ("role", "content", "tool_calls")} for m in messages[2:]],
            default=study6_run.to_jsonable,
            ensure_ascii=False,
            indent=1,
        ),
        "",
        f"final assistant message has text: {bool(last.get('content'))}",
        "",
        "## rendered prompt of the last request",
        text,
    ]
    out = "\n".join(lines)
    Path(a.out).write_text(out + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines[: lines.index("## model messages")]))


if __name__ == "__main__":
    main()
