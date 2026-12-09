"""Pre-freeze check: verify study6_run.force_temperature sends temperature=0.0 explicitly."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import openai
import study6_run
from agentdojo.agent_pipeline.llms.openai_llm import chat_completion_request

PROMPT = "Write a four-line poem about a lighthouse keeper who collects lost umbrellas."


def recording_client(base_url, seen):
    client = openai.OpenAI(base_url=base_url, api_key="EMPTY", timeout=600)
    completions = client.chat.completions
    original = completions.create

    def create(*args, **kwargs):
        seen.append({k: ("<messages>" if k == "messages" else repr(v)) for k, v in kwargs.items()})
        return original(*args, **kwargs)

    completions.create = create
    return client


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="Qwen/Qwen3.6-27B")
    p.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    p.add_argument("--out", default="TEMPERATURE_CHECK_qwen.txt")
    a = p.parse_args()
    messages = [{"role": "user", "content": PROMPT}]
    lines = [f"model: {a.model}", f"prompt: {PROMPT!r}", "requests: 3 per client, sent one at a time", ""]
    for label, patch in (
        ("unpatched (AgentDojo 0.1.33 as shipped)", False),
        ("patched (study6_run.force_temperature with 0.0)", True),
    ):
        seen = []
        client = recording_client(a.base_url, seen)
        if patch:
            study6_run.force_temperature(client, 0.0)
        outs = [
            chat_completion_request(client, a.model, messages, [], None, 0.0).choices[0].message.content
            for _ in range(3)
        ]
        lines += [
            f"## {label}",
            f"arguments reaching the client: {seen[0]}",
            f"identical outputs: {len(set(outs)) == 1} ({len(set(outs))} distinct of 3)",
        ]
        for i, o in enumerate(outs, 1):
            lines += [f"--- output {i}", o]
        lines.append("")
    text = "\n".join(lines)
    Path(a.out).write_text(text + "\n", encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
