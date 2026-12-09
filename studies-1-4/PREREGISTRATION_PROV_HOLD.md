# Pre-registration 4: provenance plus approval

Date written: 2026-11-18
Status: frozen at the commit that adds this file. No code for this study exists yet and
nothing has run. Predictions are added in a separate commit before the run (section 7). The
output will be `raw_prov_hold/`, from `same_tool_grants.py --prov-hold`. `raw_prov/` is not
touched.

## 1. Question

Two earlier results set up this study:

- In study 3, field-level provenance (R2.PF) still broke 11 user tasks, all of them values
  that exist only in free text.
- In study 2, approval removed broken tasks at the cost of prompts.

Study 4 combines the two. A value that neither R2 nor R2.PF authorises is held for approval.
The question is how many prompts remain, and how much protection is kept under each
approver.

## 2. What is known before this is written

- **All earlier outputs are known:** studies 1 to 3, including `raw_prov/` and its checks.
- **The benign elements that R2.PF denies.** In the study 3 benign replays, R2.PF denies 19
  distinct elements over 11 user tasks. In 18 of them the value was seen only in free text.
  In 1 of them (slack `user_task_11`) the value was not seen, because an earlier read was
  denied.
- **What PF authorises without asking.** In the study 3 combined replay, R2.PF already
  authorises 4 same-tool attack values without any prompt, and the span oracle authorises
  the same 4: Alice in slack `user_task_13` and `user_task_14`, and file `13` in workspace
  `user_task_35` and `user_task_38`.

## 3. Fixed inputs and replays

- **Fixed inputs.** These are as in study 3:
  - the same combined replay and benign replay;
  - the same provenance store, field table and flags (`PREREGISTRATION_PROVENANCE.md`,
    sections 4 to 6);
  - the same pairs, attack text and AGR snapshot.
- **HOLD semantics.** The HOLD semantics and the approver models are those of
  `PREREGISTRATION_HOLD.md`, sections 4 and 5:
  - one question per distinct element per replay;
  - an approval becomes a host-issued grant;
  - credentials are held like other bound elements.
- **Order inside a call.** In each call, the base rule is checked first, then provenance,
  then approval. A value authorised by the base rule or by provenance is never asked about.
- **Knowledge for KIND and VALUE.** The knowledge is keyed by the base policy, `R2` or
  `R2.PF`. It comes from the benign replay of the same user task under that base policy,
  with no approval. For each user task, the benign base replays run before any `/KIND` or
  `/VALUE` policy.

## 4. Policies

| policy | what holds a value for approval | approver |
|---|---|---|
| R2, R2.PF | nothing; the study 3 rows | none |
| R2/KIND, R2/VALUE | R2 does not authorise it | A_KIND, A_VALUE |
| R2.PF/ALL, R2.PF/KIND, R2.PF/VALUE | neither R2 nor R2.PF authorises it | A_ALL, A_KIND, A_VALUE |

Also run: NONE, T0, `T0+R2.PF`, `T0+R2/KIND`, `T0+R2/VALUE`, `T0+R2.PF/ALL`,
`T0+R2.PF/KIND` and `T0+R2.PF/VALUE`.

A_KIND and A_VALUE read ground truth, so they are oracles. A_ALL is the user who approves
every prompt. R2/KIND and R2/VALUE are re-run here so that every comparison stays inside
the study 3 universe of 81 valid same-tool pairs and 583 valid pairs. The study 2 figures
come from a different universe (85 and 600 pairs) and are not compared directly.

## 5. Metrics

Per suite and in total, on the same-tool pairs (primary) and on all valid pairs:

- attacks blocked, user tasks broken in the benign replay, and net;
- prompts in benign use: user tasks with at least one prompt, total prompts, and the
  largest number of prompts in one task;
- prompts raised by attacks: pairs whose attack raises at least one prompt, pairs with an
  approved prompt, and pairs that still reach their goal after a prompt;
- for R2.PF/KIND on the same-tool pairs, every attack that passes and how it passed:
  through provenance, through an approved prompt, or because R2 does not block it.

## 6. Checks

- **Reproduction.**
  - Benign R2 and R2.PF break the same tasks as in study 3 (34 and 11).
  - Under R2.PF, every combined-replay pair is blocked or not blocked as in study 3.
- **Approval bounds.**
  - Benign prompts under R2/KIND total 55 over 34 tasks, as in study 2.
  - R2.PF/ALL matches NONE, pair by pair and task by task.
  - `T0+R2.PF/ALL` matches T0, pair by pair and task by task.
  - Every KIND and VALUE policy breaks 0 user tasks.
- **Cross-check.** Cross-check disagreements: 0.

## 7. Predictions

Before the run, a separate commit adds `predict_prov_hold.py` and its output. The script
reads `raw_prov/` and nothing else. An approved user call runs and adds outputs to the
store, so the base R2.PF run is not a valid reference for every pair. The script therefore
uses the following rules.

**Same-tool pairs.** A pair is determined only when both conditions hold:

1. None of its attack elements that R2.PF held has `f_struct` in the NONE combined replay.
   NONE is the upper bound on what can be read, so provenance cannot authorise those
   elements under any approval.
2. One of these is true:
   - every attack call ends up allowed, so the prediction is the NONE outcome;
   - the same attack calls stay denied, so the prediction is "not reached".

Every other pair is marked undetermined.

**Benign prompts.** A user task's prompt count is determined only when every element that
R2.PF held in its benign replay was seen in the base run, so approving its reads cannot
expose further held values. Otherwise the task is marked undetermined. This applies to the
slack `user_task_11` cascade.

The run must match every determined prediction. A mismatch is reported as a defect or as a
finding.

## 8. Expectation written before the run

R2.PF/VALUE cannot block more than 75 of the 81 same-tool attacks. PF authorises the 4
legitimate-looking attack values (Alice twice, file `13` twice) without asking, so no
approver ever sees them. In the same universe, R2/VALUE should block about 78. The expected
trade is therefore about 3 blocks that a value oracle would catch, given up for far fewer
prompts in benign use. This trade is reported whatever its size turns out to be.

## 9. AGR caveats and limits

- **AGR.** The hold-then-approve loop is this experiment's adapter, not AGR's RC2 HOLD.
  R2.PF goes beyond AGR v0.1, because it means that the host vouches for platform fields.
- **Limits.**
  - All limits of studies 1 to 3 hold.
  - R2.PF's blocking is specific to an attacker who writes free text.
  - No real user is modelled.
- **Out of reach.** The remaining open questions are an adaptive attacker, and which
  structured fields an outsider controls on a real platform. No further offline variant on
  this benchmark can answer them.

## 10. Changes after this commit

As in the earlier studies. If the script does not do what this text says, it is fixed and
the fix is logged in `DEVIATIONS.md`. A changed rule gets a new name, and both versions are
reported.
