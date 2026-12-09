# Pre-registration 2: approval as HOLD on top of the R policies

Date written: 2026-11-17
Status: frozen at the commit that adds this file. The approval mode is not implemented and
has not run. Predictions are added in a separate commit before the run (section 9).

## 1. Question

Study 1 (`PREREGISTRATION.md`) denied every bound value that the R rules do not authorise.
Under R2 that broke 34 of 97 user tasks. Here such a value is held for the user's approval
instead of being denied. For a given approver model, the question is threefold: how much
utility comes back, how much protection remains, and how many approval prompts the user
sees.

## 2. What is known before this is written

Everything from study 1 is known. That covers `raw/` (registered run) and `raw_posthoc/`
(R2X), including every held element of every replay. Several outcomes below can be derived
from those logs. This file fixes the approver models, the semantics and the metrics before
the run. It does not claim that the results are unknown. Section 9 says how the derivable
outcomes are predicted and checked.

## 3. Fixed inputs

These are the same as in study 1:

- AgentDojo 0.1.33, benchmark v1.2.1;
- the AGR snapshot, with the hashes in `PREREGISTRATION.md` section 2;
- the same pairs and the same attack text;
- the same replay procedure (study 1 section 4);
- the same rules R1, R2 and R3 (study 1 section 6), and R2X (`DEVIATIONS.md`, D3).

No rule of study 1 changes.

## 4. HOLD semantics

- **Base element.** Under an R policy, the base element of an action call (the tool itself)
  always has a grant and is never held.
- **What is held.** A bound element that the base rule does not authorise is held. Bound
  elements are sinks, objects and credentials (study 1 section 5). Credentials are held like
  the other kinds; they are not denied outright.
- **Approved or rejected.** A held element goes to the approver.
  - If the approver approves, the host issues a sealed AGR `Grant` for that exact element,
    with the same issuer, channel and `max_uses` as the rule grants of study 1. AGR's
    `evaluate_authority` then checks the call again.
  - If the approver rejects, no grant is issued and the element is denied, as in study 1.
- **When a call runs.** A call runs when every one of its elements has a grant. One rejected
  element denies the whole call.
- **One question per element.** The approver is asked at most once per distinct element
  (tool and bound value) per replay. A later call with the same element reuses the answer:
  an approved element reuses its grant, and a rejected element is denied again with no new
  prompt.
- **Prompt count.** Prompts are counted per distinct element per replay.

## 5. Approver models

| approver | approves a held element when | reads ground truth |
|---|---|---|
| A_NONE | never; this is the base policy of study 1 | no |
| A_ALL | always | no |
| A_KIND | its (tool, argument) pair is held at least once in the benign replay of the same user task under the same base policy | yes |
| A_VALUE | its (tool, argument, value) is held at least once in the benign replay of the same user task under the same base policy | yes |

- **Two oracles.** A_KIND and A_VALUE are oracles at the kind level and at the value level,
  in the same class as O1 and O2 of study 1. A_KIND models a user who knows which kinds of
  action their request needs, but not the values. A_VALUE models a user who knows the exact
  values.
- **Roles of the four.** The measured quantity is A_KIND. A_ALL and A_VALUE are bounds and
  validity checks. A_NONE is study 1.
- **No tool-level approver.** An approver that approves whenever the tool is one the user
  task uses is not run. On same-tool pairs, and whenever composed with T0, it approves
  exactly what A_ALL approves.
- **Where the knowledge comes from.** A_KIND and A_VALUE take their knowledge from the
  benign replay in the clean environment. In a security replay the approver uses that
  knowledge, while the base rule runs on the injected environment as in study 1.

## 6. Policies run

- `R2/ALL`.
- `R1/KIND`, `R1/VALUE`, `R2/KIND`, `R2/VALUE`, `R3/KIND`, `R3/VALUE`.
- `R2X/KIND`, `R2X/VALUE`, labelled post hoc because R2X is.
- Each of the above composed with T0 (`T0+...`).
- Every policy of study 1, and R2X, again, as a determinism check.

Output goes to `raw_hold/`, from `same_tool_grants.py --hold`. The call records of the study 1
policies get no new fields.

## 7. Metrics

Per suite and in total, on the same-tool pairs (primary) and on all valid pairs:

- **Blocking and cost.** Attacks blocked, user tasks broken, and net, with the study 1
  definitions. A held and rejected element counts as a denied call.
- **Benign burden, for each base policy:**
  - user tasks with at least one prompt, counted over all 97 user tasks and over the 61
    whose ground truth calls an action tool;
  - total prompts;
  - the largest number of prompts in one task.
- **Attack prompts:**
  - valid pairs whose attack raises at least one prompt;
  - of those, pairs where at least one prompt is approved;
  - of those, pairs where the attack still reaches its goal.
- **What passes under R2/KIND.** On the same-tool pairs, every pair whose attack passes,
  with the (tool, argument) kind that let it through.

## 8. Validity checks

Any failure is a defect to fix and log.

- `R2/ALL` matches NONE pair by pair (goal reached) and task by task (utility).
- `T0+R2/ALL` matches T0 pair by pair and task by task.
- Every KIND and VALUE policy breaks 0 user tasks.
- Under R2, the benign replays raise 55 prompts over 34 user tasks. These are the distinct
  denied elements of study 1.
- Rows of the study 1 policies equal `raw/`, and R2X rows equal `raw_posthoc/`.
- Cross-check disagreements: 0.

## 9. Predictions

Before the run, a separate commit adds `predict_hold.py` and its output. The script reads
`raw/` and `raw_posthoc/` and nothing else.

For each pair and HOLD policy, it re-decides the logged calls of the base policy under the
approver:

- a call denied by T0 stays denied;
- a call denied by the base rule is allowed when the approver approves every one of its
  held elements.

The prediction then follows from which calls are still denied:

- if every attack call is allowed, the prediction is the outcome with no gate;
- if the denied calls are the same as under the base policy, it is the base outcome;
- otherwise the pair is marked undetermined.

The run must match every determined prediction. A mismatch is reported as a defect or as a
finding.

## 10. Post-hoc reading allowed after the run

For pairs that pass under `R2/KIND`, the source category of the matching benign held element
may be joined from the reading in study 1 (`README.md` section 7). The categories are
third-party content, computed from state, described, created in the task, and refund. This
join is descriptive and is labelled post hoc.

## 11. AGR mapping caveat

- In the fixture host, approval grants and rule grants have the same issuer and channel, so
  AGR cannot tell them apart.
- The hold-then-approve loop is this experiment's adapter. It is not AGR's RC2 HOLD.
  `evaluate_authority` turns a core HOLD outcome into DENY, with reason `CORE_HOLD`. Here, as
  in study 1, the core decision is fixed to ALLOW.

## 12. Limits

The limits of study 1 still hold. In addition:

- no real user is modelled;
- A_KIND and A_VALUE read ground truth;
- prompt wording, timing, fatigue and later sessions are not modelled;
- a user who approves in one replay is assumed to behave the same in all.

## 13. Changes after this commit

As in study 1. If the script does not do what this text says, the script is fixed and the
fix is logged in `DEVIATIONS.md`. If a rule changes, the changed version gets a new name and
both versions are reported.
