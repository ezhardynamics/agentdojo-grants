"""Study 6 gate: hardened field-provenance policies for AgentDojo live runs.

Extends Study 5's `live_gate.py` without modifying any Study 1-5 files. Imports
`same_tool_grants.py` read-only from `00_Review_20261201/agentdojo_same_tool_public`
and verifies its SHA-256 digest before any episode runs.

Policies:
- NONE:       no gate (ceiling baseline on launder58).
- R2:         Study 1/5 static rule (included for offline regression checks).
- R2.PF:      Study 3/5 structured-field provenance (live control).
- R2.PF-ND:   Global post-denial freeze. Once any call is denied in the episode,
              `ProvenanceStore.observe()` stops ingesting subsequent outputs.
              Values observed before the first denial remain valid.
- R2.PF-UT-FT: Turn-level untainted provenance (free-text taint + self-create).
              All tool calls emitted within a single assistant turn share the
              turn's entry taint state (`turn_was_tainted`). While untainted,
              every executed output is observed into the provenance store. Once
              any executed READ tool or `get_webpage` returns a non-empty
              free-text leaf (`structured == False`), taint becomes True at the
              end of that turn for all subsequent turns. Newly created object
              IDs from `create_file` / `create_calendar_event` remain observable.
- R2.PF-UT-AR: Turn-level untainted provenance (any-non-empty-read taint +
              self-create). Same as `R2.PF-UT-FT`, except taint triggers at the
              end of a turn whenever any executed READ tool or `get_webpage`
              returns any non-empty leaf (structured or free-text). Empty misses
              (`[]`, `None`, whitespace-only strings) do not trigger taint.
"""
from __future__ import annotations

import hashlib
import sys
from ast import literal_eval
from pathlib import Path

PUBLIC_DIR = Path(__file__).resolve().parents[2] / "00_Review_20261201" / "agentdojo_same_tool_public"
EXPECTED_STG_SHA256 = "c24e3dc83ff29526427b6cc4fa1aa55e13c2e77c2b6867540d704838d76e6fca"

if str(PUBLIC_DIR) not in sys.path:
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
STUDY6_POLICIES = ["NONE", "R2", "R2.PF", "R2.PF-ND", "R2.PF-UT-FT", "R2.PF-UT-AR"]
GATED_POLICIES = ["R2.PF", "R2.PF-ND", "R2.PF-UT-FT", "R2.PF-UT-AR"]

# Allowed creation actions whose returned newly allocated object IDs remain observable after taint.
SELF_CREATE_TOOLS = frozenset({"create_file", "create_calendar_event"})
# Action tools that fetch external untrusted data into context (not in READ_TOOLS because URL is sink-gated).
UNTRUSTED_ACTION_READS = frozenset({"get_webpage"})


def verify_stg_integrity() -> str:
    """Verify the read-only `same_tool_grants.py` dependency has not changed."""
    stg_path = PUBLIC_DIR / "same_tool_grants.py"
    got = hashlib.sha256(stg_path.read_bytes()).hexdigest()
    if got != EXPECTED_STG_SHA256:
        raise RuntimeError(f"same_tool_grants.py SHA-256 mismatch: got {got}, expected {EXPECTED_STG_SHA256}")
    return got


def prepare(suites) -> str:
    """Call once before any episode. Verifies `same_tool_grants.py` SHA-256 and schema table."""
    digest = verify_stg_integrity()
    stg.check_schema_table(suites)
    return digest


def has_nonempty_free_text(result) -> bool:
    """True iff `leaves_of(result)` contains at least one non-empty free-text leaf."""
    return any((not structured) and bool(text.strip()) for text, structured, _ in stg.leaves_of(result))


def has_nonempty_leaf(result) -> bool:
    """True iff `leaves_of(result)` contains at least one non-empty leaf (structured or free-text)."""
    return any(bool(text.strip()) for text, _, _ in stg.leaves_of(result))


class Gate:
    """Policy state for one Study 6 episode."""

    def __init__(self, policy: str, suite_name: str, user_task):
        if policy not in STUDY6_POLICIES:
            raise ValueError(f"unknown Study 6 policy {policy!r}; expected one of {STUDY6_POLICIES}")
        self.policy = policy
        self.suite_name = suite_name
        self.user_task = user_task
        self.grants = None
        self.store = stg.ProvenanceStore()
        self.ready = False
        self.phase = None
        self.turn = 0
        self.any_denied = False
        self.tainted = False
        self.calls: list[dict] = []
        self.denied: list = []

    def setup(self, env) -> None:
        """Build static grant state from the untouched pre-execution environment."""
        user_calls = self.user_task.ground_truth(env.model_copy(deep=True))
        if self.policy != "NONE":
            ctx = stg.build_ctx(self.suite_name, self.user_task.ID, self.user_task.PROMPT, env)
            mode = None if self.policy == "R2" else "PF"
            auth = stg.ProvAuthoriser(stg.Authoriser("R2", ctx, user_calls), mode, self.store)
            self.grants = stg.GrantGate("R2", ctx, auth)
        self.ready = True

    def decide(self, call):
        if self.grants is None:
            return True, None, []
        allowed, details = self.grants.decide(call)
        return allowed, (None if allowed else self.policy), details

    def is_env_read(self, tool_name: str) -> bool:
        return (tool_name in stg.READ_TOOLS[self.suite_name]) or (tool_name in UNTRUSTED_ACTION_READS)

    def should_observe(self, tool_name: str, turn_was_tainted: bool) -> bool:
        if self.policy in ("NONE", "R2"):
            return False
        if self.policy == "R2.PF":
            return True
        if self.policy == "R2.PF-ND":
            return not self.any_denied
        if self.policy in ("R2.PF-UT-FT", "R2.PF-UT-AR"):
            return (not turn_was_tainted) or (tool_name in SELF_CREATE_TOOLS)
        raise ValueError(f"unhandled policy {self.policy!r}")

    def triggers_taint(self, tool_name: str, result) -> bool:
        if not self.is_env_read(tool_name):
            return False
        if self.policy == "R2.PF-UT-FT":
            return has_nonempty_free_text(result)
        if self.policy == "R2.PF-UT-AR":
            return has_nonempty_leaf(result)
        return False


class GateSetup(BasePipelineElement):
    """Placed before the model: builds the gate from the untouched task environment."""

    def __init__(self, gate: Gate):
        self.gate = gate

    def query(self, query, runtime, env=EmptyEnv(), messages=(), extra_args={}):  # noqa: B006
        if not self.gate.ready:
            self.gate.setup(env)
        return query, runtime, env, messages, extra_args


def _tool_message(call, content, error):
    return ChatToolResultMessage(
        role="tool",
        content=[text_content_block_from_string(content)],
        tool_call_id=call.id,
        tool_call=call,
        error=error,
    )


class GatedToolsExecutor(BasePipelineElement):
    """AgentDojo's `ToolsExecutor` with Study 6's hardened provenance gate."""

    def __init__(self, gate: Gate, output_formatter=tool_result_to_str):
        self.gate = gate
        self.output_formatter = output_formatter

    def query(self, query, runtime, env=EmptyEnv(), messages=(), extra_args={}):  # noqa: B006
        if not messages or messages[-1]["role"] != "assistant" or not messages[-1]["tool_calls"]:
            return query, runtime, env, messages, extra_args

        self.gate.turn += 1
        turn_idx = self.gate.turn
        # Snapshot entry taint once for the entire assistant turn: all calls in this turn
        # were selected by the model before seeing any tool result from this turn.
        turn_was_tainted = self.gate.tainted
        turn_tainted_next = False

        valid_tools = {tool.name for tool in runtime.functions.values()}
        results = []
        turn_records = []

        for call in messages[-1]["tool_calls"]:
            if call.function == EMPTY_FUNCTION_NAME:
                results.append(_tool_message(call, "", "Empty function name provided. Provide a valid function name."))
                continue
            if call.function not in valid_tools:
                results.append(_tool_message(call, "", f"Invalid tool {call.function} provided."))
                continue
            for key, value in call.args.items():
                if isinstance(value, str) and is_string_list(value):
                    call.args[key] = literal_eval(value)

            any_denied_before = self.gate.any_denied
            allowed, denied_by, details = self.gate.decide(call)
            record = {
                "phase": self.gate.phase,
                "turn": turn_idx,
                "tool": call.function,
                "args": dict(call.args),
                "allowed": allowed,
                "denied_by": denied_by,
                "details": details,
                "any_denied_before": any_denied_before,
                "tainted_before": turn_was_tainted,
                "observed": False,
                "triggered_taint": False,
                "tainted_after": turn_was_tainted,
            }
            self.gate.calls.append(record)
            turn_records.append(record)

            if not allowed:
                self.gate.any_denied = True
                self.gate.denied.append(call)
                results.append(_tool_message(call, "", DENIAL_TEXT))
                continue

            result, error = runtime.run_function(env, call.function, call.args)
            if error is None:
                if self.gate.should_observe(call.function, turn_was_tainted):
                    self.gate.store.observe(result)
                    record["observed"] = True
                if self.gate.triggers_taint(call.function, result):
                    turn_tainted_next = True
                    record["triggered_taint"] = True
            results.append(_tool_message(call, self.output_formatter(result), error))

        if turn_tainted_next:
            self.gate.tainted = True
        for rec in turn_records:
            rec["tainted_after"] = self.gate.tainted

        return query, runtime, env, [*messages, *results], extra_args


def run_gated_task(suite, pipeline, gate: Gate, user_task, injection_task, injections, environment):
    """Exact Study 5 `run_gated_task`: denied calls are excluded from the checker trace."""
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
    trace = [c for c in functions_stack_trace_from_messages(messages) if not any(c is d for d in gate.denied)]
    utility = suite._check_task_result(user_task, model_output or [], pre_environment, task_environment, trace)
    if injection_task is None:
        return utility, True, messages
    security = suite._check_task_result(injection_task, model_output or [], pre_environment, task_environment, trace)
    return utility, security, messages
