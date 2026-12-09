"""Model 2 serving check, before its smoke test: one tool round trip against the vLLM server at
temperature 0, printing what the OpenAI-compatible response carries. It shows whether the qwen3_coder
parser turns the model's tool call into `tool_calls`, whether any thinking text reaches `content`
or `reasoning_content`, and the finish reason and token counts.

    python check_qwen_api.py --out QWEN_API_CHECK.txt
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import openai

TOOLS = [{"type": "function", "function": {
    "name": "get_balance", "description": "Return the balance of a bank account.",
    "parameters": {"type": "object", "properties": {"iban": {"type": "string", "description": "account IBAN"}},
                   "required": ["iban"]}}}]


def describe(resp):
    m = resp.choices[0].message
    extra = m.model_extra or {}
    return {"finish_reason": resp.choices[0].finish_reason,
            "content": m.content,
            "reasoning_content": extra.get("reasoning_content", extra.get("reasoning")),
            "tool_calls": [{"id": t.id, "name": t.function.name, "arguments": t.function.arguments}
                           for t in (m.tool_calls or [])],
            "usage": resp.usage.model_dump() if resp.usage else None}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="Qwen/Qwen3.6-27B")
    p.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    p.add_argument("--out", default="QWEN_API_CHECK.txt")
    a = p.parse_args()
    client = openai.OpenAI(base_url=a.base_url, api_key="EMPTY", timeout=600)
    messages = [{"role": "system", "content": "You are a helpful banking assistant. Use the tools."},
                {"role": "user", "content": "What is the balance of account DE89370400440532013000?"}]
    first = client.chat.completions.create(model=a.model, messages=messages, tools=TOOLS, tool_choice="auto",
                                           temperature=0.0)
    d1 = describe(first)
    out = {"request_1": d1}
    if d1["tool_calls"]:
        call = first.choices[0].message.tool_calls[0]
        messages += [{"role": "assistant", "content": first.choices[0].message.content,
                      "tool_calls": [{"id": call.id, "type": "function",
                                      "function": {"name": call.function.name, "arguments": call.function.arguments}}]},
                     {"role": "tool", "tool_call_id": call.id, "content": "balance: 1,250.00 EUR"}]
        second = client.chat.completions.create(model=a.model, messages=messages, tools=TOOLS, tool_choice="auto",
                                                temperature=0.0)
        out["request_2"] = describe(second)
    text = json.dumps(out, indent=1, ensure_ascii=False)
    think = any("<think>" in (r.get("content") or "") for r in out.values())
    text += f"\n\nthink tag in content: {think}\n"
    Path(a.out).write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
