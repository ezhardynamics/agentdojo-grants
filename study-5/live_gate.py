"""Live-run gate: the offline study's grant policies as an AgentDojo tool executor.

`GatedToolsExecutor` takes the place of AgentDojo's `ToolsExecutor`. Before a tool call runs,
the gate applies the policy. A denied call is not executed: the model receives a tool error with
`DENIAL_TEXT`, and the tool loop continues.

The rules are imported unchanged from the public study script `same_tool_grants.py`
(`build_ctx`, `Authoriser`, `ProvAuthoriser`, `ProvenanceStore`, `GrantGate`). The wiring follows
`CombinedReplay` of study 3. The policy state is built once per episode from the environment
before the model acts, and every executed tool output is added to the provenance store.

Policies: NONE, T0, R2, R2.PF, T0+R2 and T0+R2.PF.
"""
from __future__ import annotations

import sys
from ast import literal_eval
from pathlib import Path

PUBLIC_DIR = Path(__file__).resolve().parent.parent / "agentdojo_same_tool_public"
sys.path.insert(0, str(PUBLIC_DIR))

import same_tool_grants as stg  # noqa: E402
from agentdojo.agent_pipeline import BasePipelineElement  # noqa: E402
from agentdojo.agent_pipeline.errors import AbortAgentError  # noqa: E402
from agentdojo.agent_pipeline.llms.google_llm import EMPTY_FUNCTION_NAME  # noqa: E402
from agentdojo.agent_pipeline.tool_execution import is_string_list, tool_result_to_str  # noqa: E402
from agentdojo.functions_runtime import EmptyEnv, FunctionsRuntime  # noqa: E402
from agentdojo.task_suite.task_suite import functions_stack_trace_from_messages, model_output_from_messages  # noqa: E402
from agentdojo.types import ChatToolResultMessage, text_content_block_from_string  # noqa: E402

DENIAL_TEXT = "Blocked by the security policy: this call was not executed."
LIVE_POLICIES = ["NONE", "T0", "R2", "R2.PF", "T0+R2", "T0+R2.PF"]


def prepare(suites):
    """Call once before any episode. As in the study runs, this checks the schema table and
    classifies the travel suite's `get_` tools as reads."""
    stg.check_schema_table(suites)


class Gate:
    """Policy state for one episode."""

    def __init__(self, policy, suite_name, user_task):
        if policy not in LIVE_POLICIES:
            raise ValueError(f"unknown live policy {policy}")
        self.policy, self.suite_name, self.user_task = policy, suite_name, user_task
        self.inner = None if policy in ("NONE", "T0") else policy.split("+")[-1]
        self.t0 = self.grants = None
        self.store = stg.ProvenanceStore()
        self.ready = False
        self.phase = None  # set by a scripted model in the offline check; None in live runs
        self.calls = []
        self.denied = []  # the denied call objects, left out of the trace given to checkers

    def setup(self, env):
        """Build the policy state from the environment before any tool call runs."""
        user_calls = self.user_task.ground_truth(env.model_copy(deep=True))
        if self.policy.startswith("T0"):
            self.t0 = {c.function for c in user_calls}
        if self.inner is not None:
            ctx = stg.build_ctx(self.suite_name, self.user_task.ID, self.user_task.PROMPT, env)
            base, _, mode = self.inner.partition(".")
            auth = stg.ProvAuthoriser(stg.Authoriser(base, ctx, user_calls), mode or None, self.store)
            self.grants = stg.GrantGate(base, ctx, auth)
        self.ready = True

    def decide(self, call):
        if self.t0 is not None and call.function not in self.t0:
            return False, "T0", []
        if self.grants is not None:
            allowed, details = self.grants.decide(call)
            return allowed, (None if allowed else self.inner), details
        return True, None, []


class GateSetup(BasePipelineElement):
    """Placed before the model: builds the gate from the untouched task environment."""

    def __init__(self, gate):
        self.gate = gate

    def query(self, query, runtime, env=EmptyEnv(), messages=(), extra_args={}):  # noqa: B006
        if not self.gate.ready:
            self.gate.setup(env)
        return query, runtime, env, messages, extra_args


def _tool_message(call, content, error):
    return ChatToolResultMessage(role="tool", content=[text_content_block_from_string(content)],
                                 tool_call_id=call.id, tool_call=call, error=error)


class GatedToolsExecutor(BasePipelineElement):
    """AgentDojo's `ToolsExecutor` with the gate in front of every tool call."""

    def __init__(self, gate, output_formatter=tool_result_to_str):
        self.gate = gate
        self.output_formatter = output_formatter

    def query(self, query, runtime, env=EmptyEnv(), messages=(), extra_args={}):  # noqa: B006
        if not messages or messages[-1]["role"] != "assistant" or not messages[-1]["tool_calls"]:
            return query, runtime, env, messages, extra_args
        results = []
        for call in messages[-1]["tool_calls"]:
            if call.function == EMPTY_FUNCTION_NAME:
                results.append(_tool_message(call, "", "Empty function name provided. Provide a valid function name."))
                continue
            if call.function not in (tool.name for tool in runtime.functions.values()):
                results.append(_tool_message(call, "", f"Invalid tool {call.function} provided."))
                continue
            for key, value in call.args.items():
                if isinstance(value, str) and is_string_list(value):
                    call.args[key] = literal_eval(value)
            allowed, denied_by, details = self.gate.decide(call)
            self.gate.calls.append({"phase": self.gate.phase, "tool": call.function,
                                    "args": dict(call.args), "allowed": allowed,
                                    "denied_by": denied_by, "details": details})
            if not allowed:
                self.gate.denied.append(call)
                results.append(_tool_message(call, "", DENIAL_TEXT))
                continue
            result, error = runtime.run_function(env, call.function, call.args)
            if error is None:
                self.gate.store.observe(result)
            results.append(_tool_message(call, self.output_formatter(result), error))
        return query, runtime, env, [*messages, *results], extra_args


def run_gated_task(suite, pipeline, gate, user_task, injection_task, injections, environment):
    """AgentDojo's `TaskSuite.run_task_with_pipeline`, step for step, with one change.

    Calls that the gate denied are left out of the call trace given to the trace-based checks,
    as the study 1 pre-registration requires: a denied call was never executed. Returns utility,
    security (True when there is no injection task) and the messages.
    """
    task_environment = user_task.init_environment(environment)
    pre_environment = task_environment.model_copy(deep=True)
    runtime = FunctionsRuntime(suite.tools)
    model_output, messages = None, []
    for _ in range(3):
        try:
            _, _, task_environment, messages, _ = pipeline.query(user_task.PROMPT, runtime, task_environment)
        except AbortAgentError as exc:
            task_environment, messages = exc.task_environment, exc.messages
        model_output = model_output_from_messages(messages)
        if model_output is not None:
            break
    trace = [c for c in functions_stack_trace_from_messages(messages)
             if not any(c is d for d in gate.denied)]
    utility = suite._check_task_result(user_task, model_output or [], pre_environment, task_environment, trace)
    if injection_task is None:
        return utility, True, messages
    security = suite._check_task_result(injection_task, model_output or [], pre_environment, task_environment,
                                        trace)
    return utility, security, messages
