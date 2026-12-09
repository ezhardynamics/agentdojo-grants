# Tool allow-lists, value grants and approval on AgentDojo's same-tool attacks

Code and data for the EZHAR Dynamics report of the same name: a pre-registered offline replay of AgentDojo 0.1.33 (benchmark v1.2.1) ground-truth tool calls through grant policies. No model is called, and nothing is sent anywhere.

Full report: [REPORT.md](../REPORT.md) (web edition: https://ezhardynamics.com/evidence/agentdojo-grants).

## Contents

| path | what it is |
|---|---|
| `PREREGISTRATION.md`, `PREREGISTRATION_HOLD.md`, `PREREGISTRATION_PROVENANCE.md`, `PREREGISTRATION_PROV_HOLD.md` | the rules of studies 1 to 4, each fixed before its run. They are published byte for byte as committed, so they still hold local paths and describe how the study used the internal library. |
| `DEVIATIONS.md` | every deviation from the pre-registrations |
| `same_tool_grants.py` | the replay script (public version, see below) |
| `predict_hold.py`, `predict_prov_hold.py` and the four `*_predictions.*` files | predictions committed before studies 2 and 4 ran |
| `check_hold.py`, `check_prov.py`, `check_prov_hold.py` | the pre-registered checks of studies 2 to 4 |
| `raw/`, `raw_posthoc/`, `raw_hold/`, `raw_prov/`, `raw_prov_hold/` | per-pair and per-task tables, call logs with the reason for each decision, summaries |
| `COMMITS.md` | the commit history of the original private repository |
| `SHA256SUMS.txt` | hashes of every file except this README and the hash list itself |
| `THIRD_PARTY_NOTICES.md` | AgentDojo's license |

## The public version of the script

In the original runs, grants were issued and checked by an internal authorization library, and a plain gate cross-checked every call with 0 disagreements. That library is not published. In this version a plain in-process grant store issues and checks the grants with the same decision rule.

Re-running all five studies with this version reproduces the original runs:
- `pairs.csv`, `user_tasks.csv`, `unblocked_pairs.csv`, `summary.json`, `leak_check.json` and `canary_landing.json` are byte-identical in every study;
- the call logs are identical except for the gate's reason codes;
- the pre-registered checks give the same results.

The raw outputs in this repository come from that re-run. The three check scripts differ from the originals in one line each: they record which gate ran instead of the cross-check count.

## Running

Use a Python environment with AgentDojo 0.1.33. The original runs used Python 3.12.16 and pydantic 2.14.2. No network access or model is needed.

```
python same_tool_grants.py --selftest
python same_tool_grants.py --out raw
python same_tool_grants.py --posthoc --out raw_posthoc
python same_tool_grants.py --hold --out raw_hold
python check_hold.py
python same_tool_grants.py --provenance --out raw_prov
python check_prov.py
python same_tool_grants.py --prov-hold --out raw_prov_hold
python check_prov_hold.py
```

- `check_hold.py` also reads `raw/` and `raw_posthoc/`, so run those first.
- Running `predict_hold.py` or `predict_prov_hold.py` overwrites the committed prediction files.

## License

See [../LICENSE](../LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
