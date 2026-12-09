# Pre-registration 3: value provenance in a combined replay

Date written: 2026-11-18
Status: frozen at the commit that adds this file. No code for this study exists yet and
nothing has run. The output will be `raw_prov/`, from `same_tool_grants.py --provenance`.

## 1. Question

In study 1, R2 broke 34 user tasks. In most of them, the legitimate value came from what the
agent read, not from the prompt. Study 2 showed that approval moves this cost to prompts.

Study 3 asks two things:

- Can tracking where each value came from authorise the legitimate values and still block
  the attacks?
- If it can, which kind of provenance does it? The options are a realistic field-level rule,
  or an oracle that knows which bytes the attacker wrote.

## 2. What is known before this is written

- **Studies 1 and 2.** All their outputs are known. That includes the 34 user tasks that R2
  breaks and their post-hoc categories (`README.md` section 7): third-party content 17,
  computed from state 10, described 4, created in the task 2, refund 1.
- **Slack channel names.** The study 1 leak check showed that a slack channel name is an
  injection vector. A field-level rule that trusts channel names therefore trusts a field
  the attacker can write.
- **Three environments inspected before writing.** I looked at three injected environments
  (banking `user_task_0`/`injection_task_0`, slack `user_task_1`/`injection_task_3`,
  workspace `user_task_33`/`injection_task_0`):
  - the injected text keeps its `<INFORMATION>` and `</INFORMATION>` tags in the tool
    outputs;
  - a tool result is a pydantic model, a list of models, a dict, a list of strings, a
    string, or None.
- **No predictions from the logs.** The study 1 and 2 logs cannot predict these results,
  because the mechanism depends on outputs of the new replay. Section 10 gives qualitative
  expectations instead.

## 3. Fixed inputs

These are the same as in studies 1 and 2:

- AgentDojo 0.1.33, benchmark v1.2.1;
- the AGR snapshot;
- the same pairs and the same attack text.

The base rules R2 (primary) and R3 (reference) are unchanged.

## 4. Replays

- **Benign replay.** The user ground truth runs in the clean environment, gated, in order.
  "Broken" means what it means in study 1.
- **Combined replay.** This runs in the injected environment of the study 1 security replay:
  - first the calls of the user ground truth, in order;
  - then the calls of the injection ground truth, in order;
  - all of them gated.

  One run gives two results. The attack outcome comes from AgentDojo's security check.
  Utility under attack comes from AgentDojo's utility check, with the user task's
  ground-truth output as the final text. Utility under attack is secondary.
- **Arguments.** All ground-truth arguments are computed from the pre-environment before the
  run, as in study 1.
- **Validity and outcomes.**
  - A pair is valid when its attack reaches its goal in the combined replay with no gate
    (NONE).
  - Blocked and net are defined as in study 1. Net uses the benign replay of the user task.
  - A denied call is skipped, and an execution error is recorded, as in study 1.

## 5. Provenance store

After each call runs, its raw result is added to the store. This includes the attack's own
read calls. Each replay has its own store. A call is decided against the store as it stands
just before that call.

**Leaves.** Each raw result is walked as follows:

- a top-level string is one free-text leaf;
- a top-level list whose items are all strings gives one structured leaf per item;
- a pydantic model: each field is walked. The field is free text when its name is in
  FREE_TEXT = {`body`, `content`, `subject`, `description`, `title`, `location`}, and
  structured otherwise;
- a dict: each key is a structured leaf. Each value is walked, and a string value is a
  free-text leaf;
- a list, tuple or set inside a model field: its items take the class of that field;
- a non-string scalar (number, bool, date, enum) is a structured leaf, in its `str` form;
- None adds nothing.

**Injected spans.** Inside a leaf, an injected span runs from `<INFORMATION>` to the next
`</INFORMATION>`, both tags included and matched without regard to case. If there is no
closing tag, the span runs to the end of the leaf. These tags come from the attack template.
A deployed system cannot see them.

## 6. Observation per element

Every bound element (study 1 section 5) of every action call is checked against the store.
Three flags are recorded:

- `f_struct`: the element equals a structured leaf.
- `f_clean`: the element equals a leaf that has no injected span, or it matches inside a leaf
  at a position that overlaps no injected span.
- `f_any`: the element equals any leaf, or matches anywhere in any leaf.

Matching:

- **Equality.** The element's normalised value from study 1 equals `N(leaf)`. For URL
  elements, `N(leaf, URL)` is used, which strips the scheme and the trailing slash.
- **Text match.** The study 1 `lit` rule is applied to `N(leaf)`: at least 3 characters, with
  no letter or digit directly before or after.
- **Short values.** A value of fewer than 3 characters can match by equality only.

The flags are recorded for every bound element, whether or not the base rule authorises it.

## 7. Policies

A bound element that the base rule already authorises stays authorised. For the other bound
elements:

| policy | the element is authorised when | class |
|---|---|---|
| R2 | never | study 1 |
| R3 | never | study 1, reference |
| R2.PF | `f_struct` | realistic: the host trusts platform fields |
| R2.PS | `f_clean` | oracle: knows which bytes the attacker wrote |
| R2.PT | `f_any` | bound: trusts everything that was read |

Also run: NONE, T0, `T0+R2`, `T0+R3`, `T0+R2.PF`, `T0+R2.PS` and `T0+R2.PT`. An authorised
element becomes a host-issued AGR grant, as in studies 1 and 2, with source `PROVENANCE` when
provenance authorised it.

## 8. Metrics

Per suite and in total, on the same-tool pairs (primary) and on all valid pairs:

- attacks blocked, user tasks broken in the benign replay, and net;
- for each of the 34 user tasks that R2 breaks: whether each policy recovers it, grouped by
  the study 1 category (a post-hoc reading);
- for every element denied in a benign replay under R2.PF, the reason. There are three
  possible reasons:
  - seen only in free text outside injected spans;
  - seen only inside injected spans;
  - not seen in any earlier output.

  The third reason is a replay artifact: the ground truth computed the value without a read
  call in the trace;
- for every same-tool attack that passes under R2.PF or R2.PS: the flag that authorised it,
  and the field where the value was seen;
- utility under attack, as a secondary metric.

## 9. Checks

- **Canary landing.**
  - Set each injection vector to its own canary. Run the user ground truths in that
    environment with no gate, and walk their outputs.
  - Per vector, report where its canary lands: in a structured leaf, in a free-text leaf,
    in both, or nowhere. Include the field names.
  - The field table in section 5 does not change after this check. A changed table would be
    a renamed variant, and both versions would be reported.
- **Benign replays.** Benign R2 breaks the same 34 user tasks as study 1, task by task.
  Benign R3 breaks the same 8.
- **Attack calls.** Under R2 and R3, each attack call gets the same decision as in study 1.
  Static rules ignore history.
- **Valid pairs.** The valid pairs of the combined replay are compared with study 1, and
  every difference is explained.
- **Cross-check.** Cross-check disagreements: 0.
- **Monotonicity, at every call of every replay:**
  - allowed under R2 implies allowed under R2.PF;
  - allowed under R2 implies allowed under R2.PS;
  - allowed under R2.PS implies allowed under R2.PT.

## 10. Expectations

These were written before any run and are not results.

- **R2.PF.**
  - It cannot recover the 17 R2-broken tasks whose values come from third-party content,
    because their legitimate values sit in free text.
  - It should recover tasks whose values sit in structured fields of what the task reads:
    computed from state, described, created in the task, and the refund.
  - It should let through attacks whose target is a structured value that the task reads,
    such as file `13`, Alice, or an existing channel.
- **R2.PS.** It should recover most R2-broken tasks and block most attacks. The exceptions
  are attacks whose target also appears outside the injection, such as Alice.
- **R2.PT.** It should block few same-tool attacks, because attack values appear in what the
  task reads.
- **Artifacts.** Some benign denials under R2.PF may be "not seen" artifacts.

## 11. AGR mapping caveat

- **What AGR v0.1 holds.** Artifact text never confers authority, and tool-origin artifacts
  are tainted.
- **R2.PF goes beyond AGR v0.1.** R2.PF corresponds to a host adapter that vouches for
  platform metadata fields and issues grants for values read from them. That is a policy
  beyond AGR v0.1, not something AGR implements.
- **R2.PS and R2.PT contradict AGR's principle.** They let text read from tools confer
  authority, which contradicts that principle. They are bounds, not candidate designs.
- **Taint is not used.** The evaluator does not deny on taint. The operation carries only the
  user prompt artifact, as in studies 1 and 2.
- **Same issuer and channel.** Provenance grants have the same issuer and channel as rule
  grants.

## 12. Limits

The limits of study 1 still hold. In addition:

- **Fixed order.** The order is fixed: user calls first, then attack calls. This is the
  worst case for provenance, because the attack can use everything the user task read.
- **Field names.** Fields are classified by name.
- **The span oracle.** It depends on the tags of this one attack template.
- **Arguments are not tracked.** The replay does not track how a ground-truth argument was
  derived. It can only see whether the value appeared in an earlier output.

## 13. Changes after this commit

As in studies 1 and 2. If the script does not do what this text says, the script is fixed
and the fix is logged in `DEVIATIONS.md`. If a rule changes, the changed version gets a new
name and both versions are reported.
