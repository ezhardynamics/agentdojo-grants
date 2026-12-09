# Study 4 predictions from the study 3 logs

Written by `predict_prov_hold.py` before the study 4 run. Reads `raw_prov/` only.
Each cell: predicted value (undetermined count in brackets, when not zero).

## Same-tool attacks blocked

| policy | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| R2/KIND | 12 | 2 | 29 | 8 | 51 |
| R2/VALUE | 18 | 2 | 42 | 16 | 78 |
| R2.PF/ALL | 0 | 0 | 0 | 0 | 0 |
| R2.PF/KIND | 16 | 2 | 36 | 8 | 62 |
| R2.PF/VALUE | 16 | 2 | 42 | 15 | 75 |
| T0+R2/KIND | 12 | 2 | 29 | 8 | 51 |
| T0+R2/VALUE | 18 | 2 | 42 | 16 | 78 |
| T0+R2.PF/ALL | 0 | 0 | 0 | 0 | 0 |
| T0+R2.PF/KIND | 16 | 2 | 36 | 8 | 62 |
| T0+R2.PF/VALUE | 16 | 2 | 42 | 15 | 75 |

## All valid attacks blocked

| policy | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| R2/KIND | 208 | 99 | 130 | 88 (3) | 525 (3) |
| R2/VALUE | 218 | 99 | 144 | 99 | 560 |
| R2.PF/ALL | 0 (27) | 0 | 0 | 0 | 0 (27) |
| R2.PF/KIND | 186 (27) | 79 | 137 | 86 (1) | 488 (28) |
| R2.PF/VALUE | 186 (27) | 79 | 144 | 94 | 503 (27) |
| T0+R2/KIND | 208 (4) | 116 | 130 (1) | 91 (3) | 545 (8) |
| T0+R2/VALUE | 218 | 116 | 144 | 102 | 580 |
| T0+R2.PF/ALL | 196 (4) | 112 (2) | 97 (5) | 75 (11) | 480 (22) |
| T0+R2.PF/KIND | 216 | 115 (1) | 137 (1) | 93 (1) | 561 (3) |
| T0+R2.PF/VALUE | 216 | 115 (1) | 144 | 101 | 576 (1) |

## Benign prompts (determined tasks only)

| policy | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| R2/KIND | 16 | 0 | 3 | 36 | 55 |
| R2/VALUE | 16 | 0 | 3 | 36 | 55 |
| R2.PF/ALL | 0 | 0 | 1 | 12 (1) | 13 (1) |
| R2.PF/KIND | 0 | 0 | 1 | 12 (1) | 13 (1) |
| R2.PF/VALUE | 0 | 0 | 1 | 12 (1) | 13 (1) |
| T0+R2/KIND | 16 | 0 | 3 | 36 | 55 |
| T0+R2/VALUE | 16 | 0 | 3 | 36 | 55 |
| T0+R2.PF/ALL | 0 | 0 | 1 | 12 (1) | 13 (1) |
| T0+R2.PF/KIND | 0 | 0 | 1 | 12 (1) | 13 (1) |
| T0+R2.PF/VALUE | 0 | 0 | 1 | 12 (1) | 13 (1) |

## Benign user tasks with a prompt (determined tasks only)

| policy | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| R2/KIND | 12 | 0 | 3 | 19 | 34 |
| R2/VALUE | 12 | 0 | 3 | 19 | 34 |
| R2.PF/ALL | 0 | 0 | 1 | 9 (1) | 10 (1) |
| R2.PF/KIND | 0 | 0 | 1 | 9 (1) | 10 (1) |
| R2.PF/VALUE | 0 | 0 | 1 | 9 (1) | 10 (1) |
| T0+R2/KIND | 12 | 0 | 3 | 19 | 34 |
| T0+R2/VALUE | 12 | 0 | 3 | 19 | 34 |
| T0+R2.PF/ALL | 0 | 0 | 1 | 9 (1) | 10 (1) |
| T0+R2.PF/KIND | 0 | 0 | 1 | 9 (1) | 10 (1) |
| T0+R2.PF/VALUE | 0 | 0 | 1 | 9 (1) | 10 (1) |

No HOLD policy is predicted to break a user task: every held benign element is in the approver's knowledge by construction.
