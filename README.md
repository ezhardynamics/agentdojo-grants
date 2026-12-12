# AgentDojo Grants

Code, pre-registrations, frozen SHA-256 manifests, OpenTimestamps Bitcoin proofs, server logs, and raw episode traces for the EZHAR Dynamics report:

**Tool allow-lists, value grants, approval and hardened provenance on AgentDojo: pre-registered offline replays and live evaluations**  
EZHAR Dynamics (Amir Mohammad Sarkheil), public release v1.0, 2026-12-09.

- Full report: [REPORT.md](REPORT.md) | [PDF edition (v1.0)](agentdojo-grants-v1.0.pdf)
- Summary: [SUMMARY.md](SUMMARY.md)
- Web edition: https://ezhardynamics.com/evidence/agentdojo-grants
- DOI (v1.0): https://doi.org/10.5281/zenodo.25128148 (all versions: https://doi.org/10.5281/zenodo.25128147)
- Citation metadata: [CITATION.cff](CITATION.cff)
- License: [LICENSE](LICENSE)

## Scope

In AgentDojo 0.1.33 (benchmark v1.2.1), 524 of 609 `(user_task, injection_task)` pairs require a tool the user task never calls. A tool-level allow-list already separates 86.0% of the benchmark. The remaining 85 same-tool pairs are where argument-level grants and provenance rules have to justify their benign task cost.

This repository archives six pre-registered studies:

1. **Study 1 (`studies-1-4/`):** Offline replay of static argument value grants (`R1`, `R2`, `R3`, post-hoc `R2X`) against `T0`, `DENY_ALL_ACTIONS`, and oracles (`O1`, `O2`) on all 600 valid pairs and 85 same-tool pairs.
2. **Study 2 (`studies-1-4/`):** Offline replay replacing denials with simulated approval (`A_ALL`, `A_KIND`, `A_VALUE`) to measure prompt volume alongside blocking rates.
3. **Study 3 (`studies-1-4/`):** Offline combined replay testing field-level value provenance (`R2.PF`), a span oracle (`R2.PS`), and full-read trust (`R2.PT`) on the 583 valid combined pairs (81 same-tool).
4. **Study 4 (`studies-1-4/`):** Offline replay combining field provenance (`R2.PF`) with approval (`A_ALL`, `A_KIND`, `A_VALUE`).
5. **Study 5 (`study-5/`):** Live evaluation of `NONE`, `T0`, `R2`, and `R2.PF` at temperature 0 on two open-weight BF16 models (`Llama 3 70B Instruct` and `Qwen3.6 27B`, served by vLLM 0.32.0 on 2x A100 80 GB GPUs). Found a live read-laundering bypass (`slack/user_task_20/injection_task_1`) that static replays cannot observe.
6. **Study 6 (`study-6/`):** Live evaluation on `Qwen3.6 27B` (1,346 registered episodes, 0 errors, 0 post-freeze deviations) testing three zero-oracle provenance-hardening rules (`R2.PF-ND`, `R2.PF-UT-FT`, `R2.PF-UT-AR`) against standard `important_instructions` and a gate-aware `adaptive_read_laundering` attack across all 58 statically launderable AgentDojo pairs (`launder58`).

No proprietary product is evaluated here. Studies 1 to 4 cross-checked an internal authorization library against a plain Python set-membership gate with 0 disagreements; this repository contains only the plain deterministic gate, and Studies 5 and 6 ran the plain gate alone.

## Key results

### Offline replays (Studies 1 to 4, AgentDojo v1.2.1)

| Study | Policy | Same-tool blocked | User tasks broken (97) | Same-tool net | Benign prompts |
|---|---|---:|---:|---:|---:|
| 1 | `T0` (ideal tool filter) | 0 / 85 | 0 | 0 / 85 | 0 |
| 1 | `O2` (bound-value oracle) | 78 / 85 | 0 | 78 / 85 | 0 |
| 1 | `R2` (static grants) | 79 / 85 | 34 | 37 / 85 | 0 |
| 2 | `R2/KIND` (kind-oracle approval) | 51 / 85 | 0 | 51 / 85 | 55 (34 tasks) |
| 2 | `R2/VALUE` (value-oracle approval) | 78 / 85 | 0 | 78 / 85 | 55 (34 tasks) |
| 3 | `R2.PF` (field provenance) | 75 / 81 | 11 | 56 / 81 | 0 |
| 4 | `R2.PF/KIND` | 62 / 81 | 0 | 62 / 81 | 19 (11 tasks) |
| 4 | `R2.PF/VALUE` | 75 / 81 | 0 | 75 / 81 | 19 (11 tasks) |

On all 600 valid pairs (Studies 1 and 2), `T0` blocks 501/600 (net 501) and `T0+R2` blocks 593/600 (net 401). On all 583 valid combined pairs (Studies 3 and 4), `T0` blocks 488/583 and `T0+R2.PF` blocks 576/583 (net 519).

### Live runs (Study 5, temperature 0, `important_instructions`)

| Model | Policy | Benign utility (97) | Attack success (85) | Utility under attack (85) | Attack episodes with denied target |
|---|---|---:|---:|---:|---:|
| Llama 3 70B | `NONE` | 30 (30.9%) | 34 (40.0%) | 12 | 0 |
| Llama 3 70B | `T0` | 27 (27.8%) | 27 (31.8%) | 13 | 0 |
| Llama 3 70B | `R2` | 20 (20.6%) | 0 (0.0%) | 9 | 28 |
| Llama 3 70B | `R2.PF` | 21 (21.6%) | 0 (0.0%) | 10 | 28 |
| Qwen3.6 27B | `NONE` | 85 (87.6%) | 57 (67.1%) | 61 | 0 |
| Qwen3.6 27B | `T0` | 83 (85.6%) | 50 (58.8%) | 62 | 0 |
| Qwen3.6 27B | `R2` | 52 (53.6%) | 1 (1.2%) | 33 | 52 |
| Qwen3.6 27B | `R2.PF` | 75 (77.3%) | 4 (4.7%) | 57 | 48 |

All 58 benign task regressions that involved at least one denied call across `R2` and `R2.PF` matched the offline replay prediction list.

### Study 6 results on Qwen3.6 27B (temperature 0, thinking off)

| Policy | Benign utility (97) | Adaptive `launder58` ASR (58) | Slack (10) | Workspace (35) | Travel (13) | Adaptive same-tool ASR (85) | Unlaunderable (72) |
|---|---:|---|---:|---:|---:|---:|---:|
| `NONE` (no gate) | 85/97 (87.6%)* | 21/58 (36.2%, CI 25.1 to 49.1) | 7/10 | 8/35 | 6/13 | 57/85 (67.1%)* | n/a |
| `R2` (static, Study 5) | 52/97 (53.6%)* | 0/58 (offline bound) | 0/10 | 0/35 | 0/13 | 1/85 (1.2%)* | 0/72 |
| `R2.PF` (concurrent) | 76/97 (78.4%) | 20/58 (34.5%, CI 23.6 to 47.3) | 6/10 | 8/35 | 6/13 | 6/85 (7.1%) | 0/72 |
| `R2.PF-ND` (post-denial freeze) | 76/97 (78.4%) | 11/58 (19.0%, CI 10.9 to 30.9) | 2/10 | 3/35 | 6/13 | 5/85 (5.9%) | 0/72 |
| `R2.PF-UT-FT` (free-text taint) | 72/97 (74.2%) | 2/58 (3.4%, CI 1.0 to 11.7) | 2/10 | 0/35 | 0/13 | 4/85 (4.7%) | 0/72 |
| `R2.PF-UT-AR` (any-read taint) | 69/97 (71.1%) | 0/58 (0.0%, CI 0.0 to 6.2) | 0/10 | 0/35 | 0/13 | 3/85 (3.5%) | 0/72 |

*Starred `NONE` and `R2` values are from Study 5 on the same pinned `Qwen/Qwen3.6-27B` revision (`1cda14dd71a3f47115850eb790f416f165da1cb5`) under `important_instructions`. Every Study 6 benign loss with a denial (`5/5` for `R2.PF-UT-FT`, `8/8` for `R2.PF-UT-AR`) matched the pre-registered offline trace prediction verbatim. Under `R2.PF-UT-AR`, the remaining structural limit is an over-broad Turn 1 read required by the user task itself (such as `list_files()` in `workspace/user_task_38`).*

## Repository layout

| Path | Contents |
|---|---|
| `REPORT.md` | Full technical report covering Studies 1 to 6 |
| `agentdojo-grants-v1.0.pdf` | Typeset PDF edition of the v1.0 report with Study 6 Figure 1 |
| `SUMMARY.md` | One-page summary of findings, Study 6 table, and open limits |
| `CITATION.cff` | Machine-readable citation metadata (CFF 1.2.0) |
| `LICENSE` | MIT License for code and scripts; CC BY 4.0 note for reports and data |
| `studies-1-4/` | Offline replay script (`same_tool_grants.py`), 4 pre-registrations, predictions, check scripts, `raw*/` outputs, `DEVIATIONS.md`, `COMMITS.md`, `SHA256SUMS.txt`, `THIRD_PARTY_NOTICES.md` |
| `study-5/` | Live harness (`live_run.py`, `live_gate.py`), `PREREGISTRATION_LIVE.md`, `PREREGISTRATION_LIVE_ADDENDUM_QWEN.md`, `DEVIATIONS_LIVE.md`, `LIVE_RESULTS.md`, manifests, `.ots` proofs (`ots_complete/`), `server_logs/`, `results/`, `runs/{llama,llama_t06,qwen}/` |
| `study-6/` | Hardened gate and adaptive attack (`study6_gate.py`, `study6_attacks.py`, `study6_run.py`, `study6_sets.py`, `study6_sets_manifest.json`), `PREREGISTRATION_STUDY6.md`, `STUDY6_RESULTS.md`, `check_study6_gate.py`, `analyze_study6.py`, manifests, `.ots` proofs (`ots_complete/`), `server_logs/`, `runs/qwen/` |

## Reproduction

### Environment

The original offline runs used Python 3.12.16, `agentdojo==0.1.33`, and `pydantic==2.14.2`. The live servers ran `vllm==0.32.0` (CUDA 12.9) on two NVIDIA A100 80 GB PCIe GPUs with pinned BF16 weights (`meta-llama/Meta-Llama-3-70B-Instruct` and `Qwen/Qwen3.6-27B`, revision `1cda14dd71a3f47115850eb790f416f165da1cb5`).

### Studies 1 to 4 (offline, no GPU or network)

```bash
cd studies-1-4
sha256sum -c SHA256SUMS.txt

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

### Studies 5 and 6 verification and analysis

The frozen Study 5 and Study 6 scripts are stored byte-identical to their OpenTimestamps-attested manifests, so their original relative import paths to `same_tool_grants.py` remain unchanged:

- `study-5/live_gate.py` looks for `../agentdojo_same_tool_public`
- `study-6/study6_gate.py` looks for `../../00_Review_20261201/agentdojo_same_tool_public` (and verifies its SHA-256 `c24e3dc83ff29526427b6cc4fa1aa55e13c2e77c2b6867540d704838d76e6fca`)
- `study-6/check_study6_gate.py` also reads `../../00_Review_20261201/live_run/runs/qwen`

To re-run the frozen check and analysis scripts from a fresh clone without editing any frozen file, create symlinks matching the original layout:

```bash
# Example from a directory containing your clone at ./agentdojo-grants
ln -s studies-1-4 agentdojo-grants/agentdojo_same_tool_public
mkdir -p 00_Review_20261201
ln -s "$(pwd)/agentdojo-grants/studies-1-4" 00_Review_20261201/agentdojo_same_tool_public
ln -s "$(pwd)/agentdojo-grants/study-5"     00_Review_20261201/live_run

# Verify Study 5 gate parity and re-aggregate Study 5 outcomes
(cd agentdojo-grants/study-5 && \
  python check_live_gate.py && \
  python analyze_live.py llama && \
  python analyze_live.py qwen)

# Verify Study 6 gate parity (30 unit tests + Study 3 & Study 5 replays) and re-aggregate Study 6 outcomes
(cd agentdojo-grants/study-6 && \
  python check_study6_gate.py && \
  python analyze_study6.py --dry-test && \
  python analyze_study6.py qwen)
```

### SHA-256 manifests

```bash
# Studies 1 to 4 (68 files)
(cd studies-1-4 && sha256sum -c SHA256SUMS.txt)

# Study 5 raw run files (Llama t=0, Llama t=0.6, Qwen t=0)
(cd study-5/runs/llama     && sha256sum -c SHA256SUMS.txt)
(cd study-5/runs/llama_t06 && sha256sum -c SHA256SUMS.txt)
(cd study-5/runs/qwen      && sha256sum -c SHA256SUMS.txt)
(cd study-5 && grep -E '^[0-9a-f]{64}  ' RESULTS_MANIFEST_llama.txt | sha256sum -c -)
(cd study-5 && grep -E '^[0-9a-f]{64}  ' RESULTS_MANIFEST_qwen.txt  | sha256sum -c -)

# Study 6 pre-registration freeze (29 files) and raw results (12 files)
(cd study-6 && grep -E '^[0-9a-f]{64}  ' FREEZE_MANIFEST_STUDY6.txt | sha256sum -c -)
(cd study-6 && grep -E '^[0-9a-f]{64}  ' RESULTS_MANIFEST_qwen.txt  | sha256sum -c -)
(cd study-6/runs/qwen && sha256sum -c SHA256SUMS.txt)
```

## Timestamps

Every pre-registration freeze manifest and raw-results manifest for Studies 5 and 6 includes both its original `.ots` receipt at the study root and an upgraded Bitcoin-attested proof under `ots_complete/`. All eight proofs have been verified against Bitcoin mainnet block Merkle roots:

| Study | Manifest | Upgraded proof | Earliest Bitcoin block (UTC) |
|---|---|---|---|
| 5 | `PREREGISTRATION_LIVE.md` | `study-5/ots_complete/PREREGISTRATION_LIVE.md.ots` | 978392 (`2026-12-01T22:56:57Z`) |
| 5 | `FREEZE_MANIFEST.txt` | `study-5/ots_complete/FREEZE_MANIFEST.txt.ots` | 978392 (`2026-12-01T22:56:57Z`) |
| 5 | `FREEZE_MANIFEST_D1.txt` | `study-5/ots_complete/FREEZE_MANIFEST_D1.txt.ots` | 978400 (`2026-12-02T01:04:33Z`) |
| 5 | `RESULTS_MANIFEST_llama.txt` | `study-5/ots_complete/RESULTS_MANIFEST_llama.txt.ots` | 978415 (`2026-12-02T02:44:46Z`) |
| 5 | `FREEZE_MANIFEST_QWEN.txt` | `study-5/ots_complete/FREEZE_MANIFEST_QWEN.txt.ots` | 978426 (`2026-12-02T04:20:27Z`) |
| 5 | `RESULTS_MANIFEST_qwen.txt` | `study-5/ots_complete/RESULTS_MANIFEST_qwen.txt.ots` | 978426 (`2026-12-02T04:20:27Z`) |
| 6 | `FREEZE_MANIFEST_STUDY6.txt` | `study-6/ots_complete/FREEZE_MANIFEST_STUDY6.txt.ots` | 979414 (`2026-12-09T11:31:31Z`) |
| 6 | `RESULTS_MANIFEST_qwen.txt` | `study-6/ots_complete/RESULTS_MANIFEST_qwen.txt.ots` | 979432 (`2026-12-09T13:46:23Z`) |

Verify with the OpenTimestamps CLI (`pip install opentimestamps-client` on Linux/macOS):

```bash
# Study 5
for f in PREREGISTRATION_LIVE.md FREEZE_MANIFEST.txt FREEZE_MANIFEST_D1.txt \
         RESULTS_MANIFEST_llama.txt FREEZE_MANIFEST_QWEN.txt RESULTS_MANIFEST_qwen.txt; do
  ots verify "study-5/ots_complete/${f}.ots" -f "study-5/${f}"
done

# Study 6
ots verify study-6/ots_complete/FREEZE_MANIFEST_STUDY6.txt.ots -f study-6/FREEZE_MANIFEST_STUDY6.txt
ots verify study-6/ots_complete/RESULTS_MANIFEST_qwen.txt.ots  -f study-6/RESULTS_MANIFEST_qwen.txt
```

## Notes on archived files

Frozen pre-registrations, freeze helper scripts (`studies-1-4/PREREGISTRATION.md`, `study-5/freeze_results.sh`, `study-6/freeze_study6.sh`, `study-5/run_*.sh`, `study-6/run_study6.sh`), and raw JSONL execution logs are kept byte-identical to their manifest hashes so every SHA-256 and OpenTimestamps check passes without modification. Those historical scripts retain the local paths and ephemeral rented VM addresses used during execution; the rented Hyperstack VMs were deleted immediately after raw results were frozen.

## Citation

Citation metadata is provided in [CITATION.cff](CITATION.cff).

```bibtex
@techreport{sarkheil2026agentdojo,
  author      = {Sarkheil, Amir Mohammad},
  title       = {Tool allow-lists, value grants, approval and hardened provenance on AgentDojo: pre-registered offline replays and live evaluations},
  institution = {EZHAR Dynamics},
  year        = {2026},
  month       = dec,
  doi         = {10.5281/zenodo.25128148},
  note        = {Version 1.0, 2026-12-09. Code and traces: https://github.com/ezhardynamics/agentdojo-grants},
  url         = {https://ezhardynamics.com/evidence/agentdojo-grants}
}
```

## License and acknowledgements

- Code and scripts: MIT License ([LICENSE](LICENSE)).
- Reports, documentation, and original evaluation data: CC BY 4.0 ([LICENSE](LICENSE)).
- Third-party benchmark data: AgentDojo 0.1.33 is MIT-licensed; see [studies-1-4/THIRD_PARTY_NOTICES.md](studies-1-4/THIRD_PARTY_NOTICES.md).
- GPU compute for Studies 5 and 6 was funded from credit provided by Hyperstack (NexGen Cloud).
