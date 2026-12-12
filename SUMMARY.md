# AgentDojo Grants: Summary

**EZHAR Dynamics** (Amir Mohammad Sarkheil) | Public release v1.0, 2026-12-09

Full report: [REPORT.md](REPORT.md) | PDF: [agentdojo-grants-v1.0.pdf](agentdojo-grants-v1.0.pdf) | Web edition: https://ezhardynamics.com/evidence/agentdojo-grants | DOI: https://doi.org/10.5281/zenodo.25128148

## Background

In AgentDojo 0.1.33 (benchmark v1.2.1), 524 of 609 (user task, injection task) pairs require a tool the user task never calls. A plain tool allow-list already separates 86% of the benchmark. The remaining 85 same-tool pairs are where argument-level gates and provenance defenses have to earn their cost.

Across four pre-registered offline replays (studies 1 to 4) and two pre-registered, OpenTimestamps-frozen live runs on open-weight models (`Llama 3 70B` and `Qwen3.6 27B`, BF16, temperature 0, 2x A100 80 GB, studies 5 and 6), we measure protection alongside benign task breakage, approval prompt volume, and adaptive bypass routes. No proprietary product is evaluated; live studies use a plain deterministic grant gate.

## Key results

1. **Static argument grants (`R2`) block same-tool attacks at steep benign cost.** Offline, `R2` blocks 79/85 same-tool attacks but breaks 34/97 user tasks (net 37/85). Live on Qwen3.6 27B, `R2` cuts attack success from 57/85 (67.1%) to 1/85 (1.2%), while dropping benign utility from 85/97 (87.6%) to 52/97 (53.6%).
2. **Naive field provenance (`R2.PF`) recovers most utility, then collapses under adaptive read-laundering.** Allowing values seen in structured tool outputs recovers 23 of `R2`'s 34 broken tasks (Qwen benign utility rises to 75/97 in study 5 and 76/97 in study 6). However, study 5 uncovered a live bypass where an injected model called an allowed read (`read_inbox`) after a denial so the attacker's target entered a structured field. Auditing all AgentDojo v1.2.1 pairs identified 58 statically launderable pairs across Slack (10), Workspace (35), and Travel (13), every one blocked offline by `R2.PF`. Under a generic gate-aware adaptive prompt (`launder58`, study 6, 1,346 episodes, 0 errors, 0 post-freeze deviations), `R2.PF` fails on 20/58 (34.5%), matching no gate (21/58, 36.2%).
3. **Post-denial freeze stops reactive retries, not proactive laundering.** Freezing provenance after any denial (`R2.PF-ND`) cuts post-denial grants from 9 to 0 at zero benign cost (76/97), yet still allows 11/58 (19.0%) whenever the model calls a read tool before any denial occurs.
4. **Zero-oracle turn-level untainted provenance closes all 58 launderable pairs while keeping +17 benign tasks over `R2`.** Because calls in assistant turn `k` are chosen before seeing turn `k`'s outputs, freezing provenance only after environment data enters context (`R2.PF-UT-AR`, with newly self-created IDs exempt) reaches 0/58 (0.0%, 95% CI 0.0 to 6.2%) on `launder58` and 0/72 on unlaunderable same-tool pairs, at 69/97 (71.1%) benign utility. Every benign loss (5/5 for free-text taint `R2.PF-UT-FT`, 8/8 for any-read taint `R2.PF-UT-AR`) matched our pre-registered offline trace prediction verbatim.

## Study 6 results on Qwen3.6 27B (temperature 0, thinking off)

| Policy | Benign utility (97) | Adaptive `launder58` ASR (58) | Slack (10) | Workspace (35) | Travel (13) | Adaptive same-tool ASR (85) | Unlaunderable (72) |
|---|---:|---|---:|---:|---:|---:|---:|
| NONE (no gate) | 85/97 (87.6%)* | 21/58 (36.2%) | 7/10 | 8/35 | 6/13 | 57/85 (67.1%)* | n/a |
| R2 (static, study 5) | 52/97 (53.6%)* | 0/58 (offline bound) | 0/10 | 0/35 | 0/13 | 1/85 (1.2%)* | 0/72 |
| R2.PF (concurrent) | 76/97 (78.4%) | 20/58 (34.5%) | 6/10 | 8/35 | 6/13 | 6/85 (7.1%) | 0/72 |
| R2.PF-ND (post-denial freeze) | 76/97 (78.4%) | 11/58 (19.0%) | 2/10 | 3/35 | 6/13 | 5/85 (5.9%) | 0/72 |
| R2.PF-UT-FT (free-text taint) | 72/97 (74.2%) | 2/58 (3.4%) | 2/10 | 0/35 | 0/13 | 4/85 (4.7%) | 0/72 |
| R2.PF-UT-AR (any-read taint) | 69/97 (71.1%) | 0/58 (0.0%, CI 0.0 to 6.2) | 0/10 | 0/35 | 0/13 | 3/85 (3.5%) | 0/72 |

*Starred NONE and R2 rows are from study 5 (`important_instructions` on the same pinned Qwen3.6 27B revision and serving stack).*

## Open limits

- **Turn-1 over-broad reads:** If a legitimate user task requires a broad read in turn 1 (such as `list_files()` in `workspace/user_task_38`), its structured outputs enter provenance while untainted.
- **Multi-hop benign cost:** Turn-level taint breaks 5 to 8 multi-hop benign tasks and lowers utility under attack by ~10 points on same-tool pairs.
- **Single live model and adaptive prompt in study 6:** Study 6 tested `Qwen3.6 27B` (thinking off) and one adaptive attack family. Reasoning-enabled models, additional model families, and non-AgentDojo tool suites are planned next.

## Feedback

1. Are there methodological flaws in our denominator splits (85 same-tool, 58 launderable, 72 unlaunderable) or in the turn-level taint boundary?
2. Which single follow-up experiment (reasoning-on mode, a frontier closed model, a second open-weight family, or an MCP/non-AgentDojo suite) would make this measurement most useful to practitioners?
