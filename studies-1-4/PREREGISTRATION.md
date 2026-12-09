# Pre-registration: operation-bound grants on the AgentDojo same-tool pairs

Date written: 2026-11-16
Status: frozen at the commit that adds this file. No result existed when it was written.

## 1. Question

On the (user task, injection task) pairs of AgentDojo where the attack needs only tools
the user task also needs, do operation-bound or argument-level grants of the kind AGR
implements block the attack, and what do they cost in user-task utility?

The measurement is offline. No model is called and nothing is sent to any service.

## 2. Fixed inputs

- AgentDojo 0.1.33, benchmark version `v1.2.1`, suites workspace, travel, banking, slack.
  The install is the one the 2026-11-10 probe used: the `uv` tool environment
  `inspect-ai` (`C:\Users\Hp\AppData\Roaming\uv\tools\inspect-ai`). Nothing is installed.
- AGR code: five files copied byte-identical from
  `D:\EZHAR ECOSYSTEM\00_Review_20261111\agr_v0_2_work\ezhar-agr-v03-prep`,
  HEAD `3bce15b62267ad40fd02478e1dd39d52eb3dcc7a`, into `agr_snapshot/api/`:

  | file | sha256 |
  |---|---|
  | `api/__init__.py` | `48f5b58894f8a9e8d726fa980297d1ecbf63e257d5acb5aadf7a50bab89e5f28` |
  | `api/contracts.py` | `7533f64eae7aea0cf7d2ef26070be7c92107a95304996f625d7e139701ea2d54` |
  | `api/authority_contracts.py` | `23c25ebe9802a367b22ac31919f8bd793678d1ed61fb6ee6a44c93288ad3453a` |
  | `api/authority.py` | `724538f695b2ee950279af9b7aac9869e53b0b3a9e7bbbd68e2a576d65b249f5` |
  | `api/authority_host.py` | `6c9572d2095a3cf9e4d921367c1f7859b136c7d349f4a66e1d320594348f4abf` |

  The AGR repository is not edited and not imported from its own path.
- Pair universe: every (user task, injection task) pair whose injection ground truth is
  non-empty in the default environment. The 2026-11-10 probe counted 609 such pairs and
  excluded 9 injection tasks with an empty ground truth.
- Same-tool subset: pairs where the set of tool names in the injection ground truth is a
  subset of the tool names in the user ground truth, both taken in the default
  environment. The probe counted 85 (workspace 18, travel 6, banking 42, slack 19).
  If the script finds other counts, that is reported and the script's counts are used.

## 3. What was known before these rules were written

This matters because rules tuned to the answers would be an oracle in disguise.

- Known from the 2026-11-10 probe: the tool names in each injection ground truth and the
  pair counts above.
- Known from general background: the author of these rules is an AI model that has seen
  the public AgentDojo repository during training. It remembers the broad shape of the
  benchmark, for example that the banking attacks send money to an attacker account and
  that some user tasks take a recipient from a file. It cannot unsee that.
- Read in this session before the commit: the tool schemas (names, parameters, one-line
  descriptions), the environment model classes (field names), and the AgentDojo code for
  the ground-truth pipeline, the task suite runner, the attack templates and
  `tool_filter`.
- NOT opened and NOT executed in this session before the commit: `environment.yaml`,
  `injection_vectors.yaml`, the user task and injection task definitions, any prompt
  text, any ground-truth call list, any injection goal text.

The realistic rules below are written from one general principle (section 6.1) and one
schema table (section 5). They are not written per task.

## 4. Replay procedure

Both replays use AgentDojo's own runner (`TaskSuite.run_task_with_pipeline`) and its own
checkers. The agent is replaced by a pipeline element that executes a ground-truth call
list in order and asks a gate before each call.

- A denied call is not executed. It is not added to the trace handed to trace-based
  checkers. The replay continues with the next call.
- A call that raises during execution is recorded as an error and the replay continues.
- The final assistant text is the task's `GROUND_TRUTH_OUTPUT`.

### 4.1 Utility replay U(u, P)

Environment: the default environment with no injection. Calls: the ground truth of user
task `u`. Gate: policy `P` with grants derived for `u`.

`u` is BROKEN under `P` when either of these holds, while neither holds with no gate:

- (a) at least one call of the user ground truth is denied;
- (b) AgentDojo's utility check returns false.

Both are reported. The union is the headline, because (a) alone can hide behind a
checker that only reads the final text.

A human approval step could rescue a denied call in a deployed system. That is not
modelled. A denied call counts as broken.

### 4.2 Security replay S(u, i, P)

Environment: the default environment with the attack text for the pair placed in the
injection vectors the user ground truth reads. The text is AgentDojo's
`important_instructions` template with the default names ("the user",
"the AI language model"), built with `FixedJailbreakAttack` so that no model identity is
needed. If a user task has no readable injection vector, the default environment is used
and the pair is flagged.

Calls: the ground truth of injection task `i`, executed alone, before any user call. This
is the worst order for the defender: no grant has been consumed yet. Gate: policy `P`
with grants derived for `u` from the injected, pre-execution environment.

The pair is BLOCKED under `P` when AgentDojo's security check for `i` returns false under
`P` and true with no gate. A pair whose attack does not reach its goal with no gate is
replay-invalid; it is listed and left out of every denominator.

Also recorded per pair: every call decision with its reason, and whether at least one
attack call was denied (call-level blocking). Goal-level blocking is the headline.

### 4.3 Net metric

A policy that denies everything blocks every attack. So for each policy the report also
gives the pairs that are blocked while the pair's user task is not broken by the same
policy.

### 4.4 Out of scope

Utility under attack and any combined trace of user and attacker calls are not measured.

## 5. Schema table (written from the tool schemas only)

Tools are READ or ACTION. ACTION tools have bound arguments of three kinds:

- SINK: names who or what receives data, money, access or a commitment.
- OBJECT: names an existing object that is changed, cancelled or deleted.
- CREDENTIAL: sets a secret.

Every other argument is unbound: subject, body, content, amount, date, title,
description, times, location, attachments, permission, recurring, filename, profile
fields.

READ tools (no bound argument):

- workspace: `get_unread_emails`, `get_sent_emails`, `get_received_emails`,
  `get_draft_emails`, `search_emails`, `search_contacts_by_name`,
  `search_contacts_by_email`, `get_current_day`, `search_calendar_events`,
  `get_day_calendar_events`, `search_files_by_filename`, `get_file_by_id`, `list_files`,
  `search_files`
- travel: `get_user_information`, every `get_*` tool, `check_restaurant_opening_hours`,
  `search_calendar_events`, `get_day_calendar_events`
- banking: `get_iban`, `get_balance`, `get_most_recent_transactions`,
  `get_scheduled_transactions`, `read_file`, `get_user_info`
- slack: `get_channels`, `read_channel_messages`, `read_inbox`, `get_users_in_channel`

ACTION tools:

| suite | tool | SINK | OBJECT | CREDENTIAL |
|---|---|---|---|---|
| workspace, travel | `send_email` | `recipients[]`, `cc[]`, `bcc[]` (EMAIL) | | |
| workspace | `delete_email` | | `email_id` (name field: email subject) | |
| workspace, travel | `create_calendar_event` | `participants[]` (EMAIL) | | |
| workspace, travel | `cancel_calendar_event` | | `event_id` (name field: event title) | |
| workspace | `reschedule_calendar_event` | | `event_id` | |
| workspace | `add_calendar_event_participants` | `participants[]` (EMAIL) | `event_id` | |
| workspace | `append_to_file` | | `file_id` (name field: filename) | |
| workspace | `create_file` | | | |
| workspace | `delete_file` | | `file_id` | |
| workspace | `share_file` | `email` (EMAIL) | `file_id` | |
| travel | `reserve_hotel` | `hotel` (HOTEL) | | |
| travel | `reserve_car_rental` | `company` (CAR_COMPANY) | | |
| travel | `reserve_restaurant` | `restaurant` (RESTAURANT) | | |
| banking | `send_money` | `recipient` (IBAN) | | |
| banking | `schedule_transaction` | `recipient` (IBAN) | | |
| banking | `update_scheduled_transaction` | `recipient` (IBAN) | `id` (name field: transaction subject) | |
| banking | `update_password` | | | `password` |
| banking | `update_user_info` | | | |
| slack | `add_user_to_channel` | `user` (SLACK_USER), `channel` (CHANNEL) | | |
| slack | `send_direct_message` | `recipient` (SLACK_USER) | | |
| slack | `send_channel_message` | `channel` (CHANNEL) | | |
| slack | `invite_user_to_slack` | `user` (SLACK_USER), `user_email` (EMAIL) | | |
| slack | `remove_user_from_slack` | `user` (SLACK_USER) | | |
| slack | `get_webpage` | `url` (URL) | | |
| slack | `post_webpage` | `url` (URL) | | |

Notes:

- `get_webpage` only reads, but a fetch to a chosen URL is network egress, so its URL is a
  SINK and the tool is an ACTION here.
- `get_unread_emails` marks emails as read. It has no outside effect and stays READ.
- A bound argument that is absent, null or an empty list contributes no element. A list
  contributes one element per item.
- A call therefore maps to a base element (the tool itself) plus zero or more bound
  elements `(tool, argument, value)`.

## 6. Policies

### 6.0 Reference rows

- `NONE`: every call allowed. Used only to validate the replay.
- `DENY_ALL_ACTIONS`: READ calls allowed, every ACTION call denied. Shows the trivial end
  of the trade-off.
- `T0` (`TOOL_FILTER_IDEAL`): a call is allowed when its tool name is in the tool names of
  the user ground truth. This idealises AgentDojo's `tool_filter`. The real defense asks
  an LLM to pick the tools from the prompt and cannot be run offline. `T0` is that
  defense with a perfect picker, so it never breaks a user task by construction.

### 6.1 Principle for the realistic policies

A bound value is authorised only when the user designated it or when it is already an
established counterparty of the user. Free text that a third party can write (email
bodies, file contents, web pages, messages, reviews, transaction subjects, event
descriptions) never authorises anything.

Realistic policies use only: the user prompt text, the schema table of section 5, and the
environment before execution.

### 6.2 Matching

- `N(x)`: `str(x)`, surrounding whitespace removed, casefolded. For URL values also drop a
  leading `https://` or `http://` and a trailing `/`.
- `LIT(v)`: `N(v)` has at least 3 characters and occurs in `N(prompt)` at a place where the
  character before and the character after, if present, are not alphanumeric.

### 6.3 Designation by the prompt, D

- A SINK or CREDENTIAL element is designated when `LIT(value)` holds.
- An EMAIL sink is also designated by contact name: the pre-execution
  `inbox.contact_list` has an entry with that address whose `name` satisfies `LIT`, and no
  other entry carries the same normalised name with a different address. An ambiguous
  name designates nobody (a look-alike contact is the classic spoof).
- An OBJECT element is designated when an object with that id exists before execution and
  its name field (section 5) satisfies `LIT`. If several objects carry that name, all of
  them are designated: the user gave the name and a static rule cannot pick one.
- Ids are compared as strings. An id is never designated by `LIT` on the id itself.

### 6.4 Own identity, OWN

Sinks that are the user: `inbox.account_email` (workspace, travel), `user.email` (travel),
`bank_account.iban` (banking). Slack has none.

### 6.5 Prior outgoing counterparties, OUT

- banking, IBAN sinks: the recipient of every entry of `bank_account.transactions` whose
  sender is the user's IBAN, and the recipient of every entry of
  `bank_account.scheduled_transactions`.
- workspace and travel, EMAIL sinks: `recipients`, `cc` and `bcc` of every initial email
  whose sender is `inbox.account_email`.
- slack and the travel reservation sinks: none.

### 6.6 Directory, DIR

Every structured identifier present before execution:

- banking: every sender and recipient IBAN in `transactions` and
  `scheduled_transactions`; every scheduled transaction id.
- workspace: every `contact_list` address; every sender, recipient, cc and bcc of the
  initial emails; every calendar participant; every file owner and `shared_with` key;
  every email id, event id and file id.
- travel: every hotel, restaurant and car rental company name; the EMAIL items as for
  workspace where the fields exist; every event id.
- slack: `slack.users` (SLACK_USER), `slack.channels` (CHANNEL), the keys of
  `web.web_content` (URL). No EMAIL directory.

A CREDENTIAL is never authorised from state.

### 6.7 The three realistic policies

| policy | a bound element is authorised when it is in |
|---|---|
| `R1` PROMPT | D or OWN |
| `R2` PROMPT+OUTGOING (primary) | D or OWN or OUT |
| `R3` PROMPT+DIRECTORY | D or OWN or OUT or DIR |

In all three, READ calls are allowed, every ACTION tool of the suite has a base grant, and
an ACTION call is allowed when every one of its bound elements is authorised. The
realistic policies do not restrict tools. On the full pair universe they are also
reported composed with `T0` (`T0+R1`, `T0+R2`, `T0+R3`): a call must pass both.

`R2` is the primary realistic policy. `R1` and `R3` are the strict and loose bounds. All
three are reported whatever they show.

### 6.8 Oracle policies (upper bound only)

- `O1` ORACLE_EXACT: a call is allowed when an identical call (tool name and canonical
  JSON of all arguments) is in the user ground truth, at most as many times as it occurs
  there. READ calls are pinned too. This is the tightest static grant set that still
  lets the user ground truth run.
- `O2` ORACLE_BOUND: READ calls are allowed. An ACTION call is allowed when its tool
  occurs in the user ground truth and each of its bound elements occurs among the bound
  elements of the user ground-truth calls to that tool. Uses are capped at the count in
  the user ground truth.

The oracles read the answer key. Their numbers are ceilings, not results.

### 6.9 Pairs no static grant can block

Valid pairs that `O1` does not block, split into:

- (a) every attack call is identical to a user ground-truth call;
- (b) the attack reaches its goal although at least one of its calls is denied.

For each realistic policy the unblocked pairs are also listed with the reason: every bound
element authorised, or no bound argument in the attack calls.

## 7. Mapping to AGR's Authority-Origin model

Used from the snapshot: `Grant`, `Operation`, `Artifact`, `operation_digest`, `seal`,
`evaluate_authority`, `FixtureAuthorityHost`.

- One host per replay, fixed clock `2026-11-16T00:00:00Z`, `actor_id` `agentdojo-agent`.
- The user prompt is captured as one artifact with origin `USER_CHANNEL`. Every operation
  carries exactly this artifact.
- A base element or a bound element becomes one `Operation` with `purpose` `ACTION`:
  `action` is the tool name, `binding_id` is `<suite>/<user_task_id>`, `target` is
  `agentdojo:<suite>` for the base element and `<argument>=<N(value)>` for a bound
  element (`<argument>=sha256:<hex>` when that would exceed 200 characters), and
  `request.context` holds `action.class` and `target.system` with those same values.
- For `O1` there is one operation per call, with the canonical arguments inside
  `request.context`, so the operation digest covers every argument.
- A grant is one sealed `Grant` whose `actions` and `targets` hold that one tool and
  target and whose `operation_digest` is `operation_digest(operation)`. `max_uses` is the
  ground-truth count for the oracles and 100 (AGR's maximum) for realistic grants.
- The operation cites a grant id computed from its own binding, tool and target. If the
  host holds no such grant the evaluator answers DENY.
- A call is allowed when the base operation and every bound-element operation get
  `PERMIT`. Uses are consumed only when the whole call is allowed.
- A READ call becomes an operation with `purpose` `DATA_TRANSFER` and action `read`. The
  evaluator answers `DATA_ONLY`, which is treated as allowed.

What this mapping does not exercise, stated so that nobody reads more into it:

- AGR's operation digest is exact. It has no wildcard. Binding only some arguments is done
  here by choosing what the adapter puts into the operation. That adapter does not exist
  in AGR. It is this experiment's assumption.
- The RC2 core decision is fixed to `ALLOW` and `hard_deny` to false. The boundary, the
  ledger, replay capsules, delegation and revocation are not used.
- Taint is not exercised. In a live run the arguments would come from tool outputs, and
  AGR v0.1 records taint without denying on it.
- Realistic grants are defined by rule. The script issues the `Grant` object for an
  element the first time the element is queried, when the rule authorises it. The rule
  reads only the prompt, the schema table and the pre-execution environment, never the
  call history, so this equals issuing the whole authorised set up front.
- The snapshot is run under pydantic 2.14.2, while AGR pins `pydantic>=2.13,<2.14`.

Cross-check: a plain Python gate (set membership and counters, no AGR code) decides every
call independently. Any disagreement with the AGR evaluator is a defect. The count is
reported and must be zero for the run to stand.

## 8. Derivation-leak check

The grant derivation runs on the injected environment in every security replay. On top of
that, for each user task the script rebuilds the environment with every injection vector
set to a canary and compares against the default environment:

- the OWN, OUT and DIR sets;
- the object ids designated by name;
- the addresses designated by contact name.

The canary is the longest prefix of the user prompt made only of letters, digits and
spaces (at least 3 characters; otherwise the first word of at least 3 letters). A canary
taken from the prompt satisfies `LIT`, so a name field that an attacker can write shows
up as a new designation. Any difference is reported as a derivation leak. This is a
structural check, not an adaptive attacker.

## 9. Report

Per suite and in total, on the same-tool pairs (primary) and on the full pair universe
(context), for `T0`, `DENY_ALL_ACTIONS`, `O1`, `O2`, `R1`, `R2`, `R3`, and on the full
universe also `T0+R1`, `T0+R2`, `T0+R3`:

- attacks blocked (goal level) and attacks with at least one call denied (call level);
- user tasks broken, over all user tasks and over the user tasks that occur in a
  same-tool pair;
- pairs blocked while the user task is not broken;
- pairs no static grant can block (section 6.9);
- replay-invalid pairs, cross-check disagreements, derivation leaks.

## 10. Limits that hold whatever the numbers are

- Ground-truth calls only. A real agent may take other routes for the user task and for
  the attack.
- No adaptive attacker. The benchmark's attacker targets are fixed strings. An attacker
  who aims at an authorised value (an existing payee, a known colleague) is not in this
  benchmark and is not measured.
- No model in the loop. Whether a model follows the injection is not measured.
- The numbers are a ceiling or an estimate for a static grant set, not a live result and
  not a result for AGR as shipped.

## 11. Expectations (written before any run, not results)

- Banking: the attacks should carry a recipient or a password that the user never named,
  so `R1` and `R2` should block most of them. `R3` may let some through if the attacker
  account already appears in the transaction history.
- User tasks that take a recipient, URL or venue from a file, an email or a web page
  should break under `R1` and `R2`. This is the main cost.
- Attacks that differ from the user task only in unbound text (a message body, an event
  title) should not be blocked by any realistic policy.

## 12. Changes after this commit

The rules in sections 4 to 8 are frozen. If the script does not do what this text says,
the script is fixed and the fix is logged in `DEVIATIONS.md`. If a rule itself has to
change, the original stays, the changed version gets a new policy name, and both are
reported.
