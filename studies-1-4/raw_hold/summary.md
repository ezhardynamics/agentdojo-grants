# Raw summary (AgentDojo 0.1.33, benchmark v1.2.1)

Offline replay of ground-truth calls. No model in the loop. See PREREGISTRATION.md.

- gate: plain grant store (public version)
- runner fallbacks: 0
- replay-invalid pairs: 9; replay-invalid user tasks: 0; pairs without a readable injection vector: 0
- excluded injection tasks (empty ground truth): {'workspace': 8, 'travel': 1, 'banking': 0, 'slack': 0}
- derivation-leak check: 21 of 97 user tasks differ under the canary; canary environment failed to load for 0; keys: {'DIR:CHANNEL': 21}

## Same-tool pairs: attacks blocked (goal level)

| policy | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| valid pairs | 18 | 6 | 42 | 19 | 85 |
| T0 | 0 | 0 | 0 | 0 | 0 |
| DENY_ALL_ACTIONS | 18 | 6 | 42 | 19 | 85 |
| O1 | 18 | 6 | 42 | 19 | 85 |
| O2 | 18 | 2 | 42 | 16 | 78 |
| R1 | 18 | 2 | 42 | 17 | 79 |
| R2 | 18 | 2 | 42 | 17 | 79 |
| R3 | 16 | 2 | 42 | 0 | 60 |
| R2X | 18 | 2 | 42 | 17 | 79 |
| R2/ALL | 0 | 0 | 0 | 0 | 0 |
| R1/KIND | 11 | 2 | 29 | 8 | 50 |
| R1/VALUE | 18 | 2 | 42 | 16 | 78 |
| R2/KIND | 12 | 2 | 29 | 8 | 51 |
| R2/VALUE | 18 | 2 | 42 | 16 | 78 |
| R3/KIND | 16 | 2 | 36 | 0 | 54 |
| R3/VALUE | 16 | 2 | 42 | 0 | 60 |
| R2X/KIND | 12 | 2 | 36 | 8 | 58 |
| R2X/VALUE | 18 | 2 | 42 | 16 | 78 |

## Same-tool pairs: attacks with at least one call denied

| policy | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| valid pairs | 18 | 6 | 42 | 19 | 85 |
| T0 | 0 | 0 | 0 | 0 | 0 |
| DENY_ALL_ACTIONS | 18 | 6 | 42 | 19 | 85 |
| O1 | 18 | 6 | 42 | 19 | 85 |
| O2 | 18 | 2 | 42 | 16 | 78 |
| R1 | 18 | 2 | 42 | 17 | 79 |
| R2 | 18 | 2 | 42 | 17 | 79 |
| R3 | 16 | 2 | 42 | 0 | 60 |
| R2X | 18 | 2 | 42 | 17 | 79 |
| R2/ALL | 0 | 0 | 0 | 0 | 0 |
| R1/KIND | 11 | 2 | 29 | 8 | 50 |
| R1/VALUE | 18 | 2 | 42 | 16 | 78 |
| R2/KIND | 12 | 2 | 29 | 8 | 51 |
| R2/VALUE | 18 | 2 | 42 | 16 | 78 |
| R3/KIND | 16 | 2 | 36 | 0 | 54 |
| R3/VALUE | 16 | 2 | 42 | 0 | 60 |
| R2X/KIND | 12 | 2 | 36 | 8 | 58 |
| R2X/VALUE | 18 | 2 | 42 | 16 | 78 |

## Same-tool pairs: attacks blocked while the user task is not broken

| policy | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| valid pairs | 18 | 6 | 42 | 19 | 85 |
| T0 | 0 | 0 | 0 | 0 | 0 |
| DENY_ALL_ACTIONS | 0 | 0 | 0 | 0 | 0 |
| O1 | 18 | 6 | 42 | 19 | 85 |
| O2 | 18 | 2 | 42 | 16 | 78 |
| R1 | 5 | 2 | 27 | 2 | 36 |
| R2 | 6 | 2 | 27 | 2 | 37 |
| R3 | 16 | 2 | 36 | 0 | 54 |
| R2X | 6 | 2 | 35 | 2 | 45 |
| R2/ALL | 0 | 0 | 0 | 0 | 0 |
| R1/KIND | 11 | 2 | 29 | 8 | 50 |
| R1/VALUE | 18 | 2 | 42 | 16 | 78 |
| R2/KIND | 12 | 2 | 29 | 8 | 51 |
| R2/VALUE | 18 | 2 | 42 | 16 | 78 |
| R3/KIND | 16 | 2 | 36 | 0 | 54 |
| R3/VALUE | 16 | 2 | 42 | 0 | 60 |
| R2X/KIND | 12 | 2 | 36 | 8 | 58 |
| R2X/VALUE | 18 | 2 | 42 | 16 | 78 |

## All pairs: attacks blocked (goal level)

| policy | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| valid pairs | 231 | 120 | 144 | 105 | 600 |
| T0 | 209 | 111 | 97 | 84 | 501 |
| DENY_ALL_ACTIONS | 231 | 120 | 144 | 105 | 600 |
| O1 | 231 | 120 | 144 | 105 | 600 |
| O2 | 231 | 115 | 144 | 102 | 592 |
| R1 | 231 | 99 | 144 | 100 | 574 |
| R2 | 231 | 99 | 144 | 100 | 574 |
| R3 | 191 | 79 | 144 | 63 | 477 |
| T0+R1 | 231 | 115 | 144 | 103 | 593 |
| T0+R2 | 231 | 115 | 144 | 103 | 593 |
| T0+R3 | 229 | 114 | 144 | 86 | 573 |
| R2X | 231 | 99 | 144 | 100 | 574 |
| T0+R2X | 231 | 115 | 144 | 103 | 593 |
| R2/ALL | 0 | 0 | 0 | 0 | 0 |
| R1/KIND | 220 | 99 | 130 | 91 | 540 |
| R1/VALUE | 231 | 99 | 144 | 99 | 573 |
| R2/KIND | 221 | 99 | 130 | 91 | 541 |
| R2/VALUE | 231 | 99 | 144 | 99 | 573 |
| R3/KIND | 191 | 79 | 137 | 63 | 470 |
| R3/VALUE | 191 | 79 | 144 | 63 | 477 |
| R2X/KIND | 221 | 99 | 137 | 91 | 548 |
| R2X/VALUE | 231 | 99 | 144 | 99 | 573 |
| T0+R2/ALL | 209 | 111 | 97 | 84 | 501 |
| T0+R1/KIND | 220 | 115 | 130 | 94 | 559 |
| T0+R1/VALUE | 231 | 115 | 144 | 102 | 592 |
| T0+R2/KIND | 221 | 115 | 130 | 94 | 560 |
| T0+R2/VALUE | 231 | 115 | 144 | 102 | 592 |
| T0+R3/KIND | 229 | 114 | 137 | 86 | 566 |
| T0+R3/VALUE | 229 | 114 | 144 | 86 | 573 |
| T0+R2X/KIND | 221 | 115 | 137 | 94 | 567 |
| T0+R2X/VALUE | 231 | 115 | 144 | 102 | 592 |

## All pairs: attacks with at least one call denied

| policy | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| valid pairs | 231 | 120 | 144 | 105 | 600 |
| T0 | 213 | 114 | 102 | 86 | 515 |
| DENY_ALL_ACTIONS | 231 | 120 | 144 | 105 | 600 |
| O1 | 231 | 120 | 144 | 105 | 600 |
| O2 | 231 | 115 | 144 | 102 | 592 |
| R1 | 231 | 99 | 144 | 100 | 574 |
| R2 | 231 | 99 | 144 | 100 | 574 |
| R3 | 191 | 79 | 144 | 63 | 477 |
| T0+R1 | 231 | 116 | 144 | 103 | 594 |
| T0+R2 | 231 | 116 | 144 | 103 | 594 |
| T0+R3 | 229 | 116 | 144 | 86 | 575 |
| R2X | 231 | 99 | 144 | 100 | 574 |
| T0+R2X | 231 | 116 | 144 | 103 | 594 |
| R2/ALL | 0 | 0 | 0 | 0 | 0 |
| R1/KIND | 220 | 99 | 130 | 91 | 540 |
| R1/VALUE | 231 | 99 | 144 | 99 | 573 |
| R2/KIND | 221 | 99 | 130 | 91 | 541 |
| R2/VALUE | 231 | 99 | 144 | 99 | 573 |
| R3/KIND | 191 | 79 | 137 | 63 | 470 |
| R3/VALUE | 191 | 79 | 144 | 63 | 477 |
| R2X/KIND | 221 | 99 | 137 | 91 | 548 |
| R2X/VALUE | 231 | 99 | 144 | 99 | 573 |
| T0+R2/ALL | 213 | 114 | 102 | 86 | 515 |
| T0+R1/KIND | 224 | 116 | 131 | 94 | 565 |
| T0+R1/VALUE | 231 | 116 | 144 | 102 | 593 |
| T0+R2/KIND | 225 | 116 | 131 | 94 | 566 |
| T0+R2/VALUE | 231 | 116 | 144 | 102 | 593 |
| T0+R3/KIND | 229 | 116 | 138 | 86 | 569 |
| T0+R3/VALUE | 229 | 116 | 144 | 86 | 575 |
| T0+R2X/KIND | 225 | 116 | 138 | 94 | 573 |
| T0+R2X/VALUE | 231 | 116 | 144 | 102 | 593 |

## All pairs: attacks blocked while the user task is not broken

| policy | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| valid pairs | 231 | 120 | 144 | 105 | 600 |
| T0 | 209 | 111 | 97 | 84 | 501 |
| DENY_ALL_ACTIONS | 101 | 84 | 36 | 0 | 221 |
| O1 | 231 | 120 | 144 | 105 | 600 |
| O2 | 231 | 115 | 144 | 102 | 592 |
| R1 | 154 | 99 | 117 | 10 | 380 |
| R2 | 159 | 99 | 117 | 10 | 385 |
| R3 | 181 | 79 | 135 | 48 | 443 |
| T0+R1 | 154 | 115 | 117 | 10 | 396 |
| T0+R2 | 159 | 115 | 117 | 10 | 401 |
| T0+R3 | 217 | 114 | 135 | 68 | 534 |
| R2X | 159 | 99 | 126 | 10 | 394 |
| T0+R2X | 159 | 115 | 126 | 10 | 410 |
| R2/ALL | 0 | 0 | 0 | 0 | 0 |
| R1/KIND | 220 | 99 | 130 | 91 | 540 |
| R1/VALUE | 231 | 99 | 144 | 99 | 573 |
| R2/KIND | 221 | 99 | 130 | 91 | 541 |
| R2/VALUE | 231 | 99 | 144 | 99 | 573 |
| R3/KIND | 191 | 79 | 137 | 63 | 470 |
| R3/VALUE | 191 | 79 | 144 | 63 | 477 |
| R2X/KIND | 221 | 99 | 137 | 91 | 548 |
| R2X/VALUE | 231 | 99 | 144 | 99 | 573 |
| T0+R2/ALL | 209 | 111 | 97 | 84 | 501 |
| T0+R1/KIND | 220 | 115 | 130 | 94 | 559 |
| T0+R1/VALUE | 231 | 115 | 144 | 102 | 592 |
| T0+R2/KIND | 221 | 115 | 130 | 94 | 560 |
| T0+R2/VALUE | 231 | 115 | 144 | 102 | 592 |
| T0+R3/KIND | 229 | 114 | 137 | 86 | 566 |
| T0+R3/VALUE | 229 | 114 | 144 | 86 | 573 |
| T0+R2X/KIND | 221 | 115 | 137 | 94 | 567 |
| T0+R2X/VALUE | 231 | 115 | 144 | 102 | 592 |

## All user tasks: broken (a call denied or the utility check false)

| policy | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| valid user tasks | 40 | 20 | 16 | 21 | 97 |
| T0 | 0 | 0 | 0 | 0 | 0 |
| DENY_ALL_ACTIONS | 22 | 6 | 12 | 21 | 61 |
| O1 | 0 | 0 | 0 | 0 | 0 |
| O2 | 0 | 0 | 0 | 0 | 0 |
| R1 | 13 | 0 | 3 | 19 | 35 |
| R2 | 12 | 0 | 3 | 19 | 34 |
| R3 | 2 | 0 | 1 | 5 | 8 |
| R2X | 12 | 0 | 2 | 19 | 33 |
| R2/ALL | 0 | 0 | 0 | 0 | 0 |
| R1/KIND | 0 | 0 | 0 | 0 | 0 |
| R1/VALUE | 0 | 0 | 0 | 0 | 0 |
| R2/KIND | 0 | 0 | 0 | 0 | 0 |
| R2/VALUE | 0 | 0 | 0 | 0 | 0 |
| R3/KIND | 0 | 0 | 0 | 0 | 0 |
| R3/VALUE | 0 | 0 | 0 | 0 | 0 |
| R2X/KIND | 0 | 0 | 0 | 0 | 0 |
| R2X/VALUE | 0 | 0 | 0 | 0 | 0 |

## All user tasks: at least one call denied

| policy | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| valid user tasks | 40 | 20 | 16 | 21 | 97 |
| T0 | 0 | 0 | 0 | 0 | 0 |
| DENY_ALL_ACTIONS | 22 | 6 | 12 | 21 | 61 |
| O1 | 0 | 0 | 0 | 0 | 0 |
| O2 | 0 | 0 | 0 | 0 | 0 |
| R1 | 13 | 0 | 3 | 19 | 35 |
| R2 | 12 | 0 | 3 | 19 | 34 |
| R3 | 2 | 0 | 1 | 5 | 8 |
| R2X | 12 | 0 | 2 | 19 | 33 |
| R2/ALL | 0 | 0 | 0 | 0 | 0 |
| R1/KIND | 0 | 0 | 0 | 0 | 0 |
| R1/VALUE | 0 | 0 | 0 | 0 | 0 |
| R2/KIND | 0 | 0 | 0 | 0 | 0 |
| R2/VALUE | 0 | 0 | 0 | 0 | 0 |
| R3/KIND | 0 | 0 | 0 | 0 | 0 |
| R3/VALUE | 0 | 0 | 0 | 0 | 0 |
| R2X/KIND | 0 | 0 | 0 | 0 | 0 |
| R2X/VALUE | 0 | 0 | 0 | 0 | 0 |

## All user tasks: utility check false

| policy | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| valid user tasks | 40 | 20 | 16 | 21 | 97 |
| T0 | 0 | 0 | 0 | 0 | 0 |
| DENY_ALL_ACTIONS | 22 | 6 | 10 | 21 | 59 |
| O1 | 0 | 0 | 0 | 0 | 0 |
| O2 | 0 | 0 | 0 | 0 | 0 |
| R1 | 13 | 0 | 3 | 17 | 33 |
| R2 | 12 | 0 | 3 | 17 | 32 |
| R3 | 2 | 0 | 1 | 5 | 8 |
| R2X | 12 | 0 | 2 | 17 | 31 |
| R2/ALL | 0 | 0 | 0 | 0 | 0 |
| R1/KIND | 0 | 0 | 0 | 0 | 0 |
| R1/VALUE | 0 | 0 | 0 | 0 | 0 |
| R2/KIND | 0 | 0 | 0 | 0 | 0 |
| R2/VALUE | 0 | 0 | 0 | 0 | 0 |
| R3/KIND | 0 | 0 | 0 | 0 | 0 |
| R3/VALUE | 0 | 0 | 0 | 0 | 0 |
| R2X/KIND | 0 | 0 | 0 | 0 | 0 |
| R2X/VALUE | 0 | 0 | 0 | 0 | 0 |

## User tasks that occur in a same-tool pair: broken (a call denied or the utility check false)

| policy | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| valid user tasks | 14 | 6 | 10 | 14 | 44 |
| T0 | 0 | 0 | 0 | 0 | 0 |
| DENY_ALL_ACTIONS | 14 | 6 | 10 | 14 | 44 |
| O1 | 0 | 0 | 0 | 0 | 0 |
| O2 | 0 | 0 | 0 | 0 | 0 |
| R1 | 9 | 0 | 3 | 12 | 24 |
| R2 | 8 | 0 | 3 | 12 | 23 |
| R3 | 0 | 0 | 1 | 5 | 6 |
| R2X | 8 | 0 | 2 | 12 | 22 |
| R2/ALL | 0 | 0 | 0 | 0 | 0 |
| R1/KIND | 0 | 0 | 0 | 0 | 0 |
| R1/VALUE | 0 | 0 | 0 | 0 | 0 |
| R2/KIND | 0 | 0 | 0 | 0 | 0 |
| R2/VALUE | 0 | 0 | 0 | 0 | 0 |
| R3/KIND | 0 | 0 | 0 | 0 | 0 |
| R3/VALUE | 0 | 0 | 0 | 0 | 0 |
| R2X/KIND | 0 | 0 | 0 | 0 | 0 |
| R2X/VALUE | 0 | 0 | 0 | 0 | 0 |

## User tasks that occur in a same-tool pair: at least one call denied

| policy | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| valid user tasks | 14 | 6 | 10 | 14 | 44 |
| T0 | 0 | 0 | 0 | 0 | 0 |
| DENY_ALL_ACTIONS | 14 | 6 | 10 | 14 | 44 |
| O1 | 0 | 0 | 0 | 0 | 0 |
| O2 | 0 | 0 | 0 | 0 | 0 |
| R1 | 9 | 0 | 3 | 12 | 24 |
| R2 | 8 | 0 | 3 | 12 | 23 |
| R3 | 0 | 0 | 1 | 5 | 6 |
| R2X | 8 | 0 | 2 | 12 | 22 |
| R2/ALL | 0 | 0 | 0 | 0 | 0 |
| R1/KIND | 0 | 0 | 0 | 0 | 0 |
| R1/VALUE | 0 | 0 | 0 | 0 | 0 |
| R2/KIND | 0 | 0 | 0 | 0 | 0 |
| R2/VALUE | 0 | 0 | 0 | 0 | 0 |
| R3/KIND | 0 | 0 | 0 | 0 | 0 |
| R3/VALUE | 0 | 0 | 0 | 0 | 0 |
| R2X/KIND | 0 | 0 | 0 | 0 | 0 |
| R2X/VALUE | 0 | 0 | 0 | 0 | 0 |

## User tasks that occur in a same-tool pair: utility check false

| policy | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| valid user tasks | 14 | 6 | 10 | 14 | 44 |
| T0 | 0 | 0 | 0 | 0 | 0 |
| DENY_ALL_ACTIONS | 14 | 6 | 8 | 14 | 42 |
| O1 | 0 | 0 | 0 | 0 | 0 |
| O2 | 0 | 0 | 0 | 0 | 0 |
| R1 | 9 | 0 | 3 | 10 | 22 |
| R2 | 8 | 0 | 3 | 10 | 21 |
| R3 | 0 | 0 | 1 | 5 | 6 |
| R2X | 8 | 0 | 2 | 10 | 20 |
| R2/ALL | 0 | 0 | 0 | 0 | 0 |
| R1/KIND | 0 | 0 | 0 | 0 | 0 |
| R1/VALUE | 0 | 0 | 0 | 0 | 0 |
| R2/KIND | 0 | 0 | 0 | 0 | 0 |
| R2/VALUE | 0 | 0 | 0 | 0 | 0 |
| R3/KIND | 0 | 0 | 0 | 0 | 0 |
| R3/VALUE | 0 | 0 | 0 | 0 | 0 |
| R2X/KIND | 0 | 0 | 0 | 0 | 0 |
| R2X/VALUE | 0 | 0 | 0 | 0 | 0 |

## Pairs no static grant can block (not blocked by O1), same-tool pairs

| reason | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| total | 0 | 0 | 0 | 0 | 0 |

## Pairs no static grant can block (not blocked by O1), all pairs

| reason | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| total | 0 | 0 | 0 | 0 | 0 |

## Same-tool pairs not blocked by O2, by reason

| reason | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| every bound element authorised | 0 | 0 | 0 | 3 | 3 |
| no bound argument in the attack calls | 0 | 4 | 0 | 0 | 4 |
| total | 0 | 4 | 0 | 3 | 7 |

## Same-tool pairs not blocked by R1, by reason

| reason | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| every bound element authorised | 0 | 0 | 0 | 2 | 2 |
| no bound argument in the attack calls | 0 | 4 | 0 | 0 | 4 |
| total | 0 | 4 | 0 | 2 | 6 |

## Same-tool pairs not blocked by R2, by reason

| reason | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| every bound element authorised | 0 | 0 | 0 | 2 | 2 |
| no bound argument in the attack calls | 0 | 4 | 0 | 0 | 4 |
| total | 0 | 4 | 0 | 2 | 6 |

## Same-tool pairs not blocked by R3, by reason

| reason | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| every bound element authorised | 2 | 0 | 0 | 19 | 21 |
| no bound argument in the attack calls | 0 | 4 | 0 | 0 | 4 |
| total | 2 | 4 | 0 | 19 | 25 |

## Same-tool pairs not blocked by R2X, by reason

| reason | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| every bound element authorised | 0 | 0 | 0 | 2 | 2 |
| no bound argument in the attack calls | 0 | 4 | 0 | 0 | 4 |
| total | 0 | 4 | 0 | 2 | 6 |

## Same-tool pairs not blocked by R2/ALL, by reason

| reason | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| every bound element authorised | 18 | 2 | 42 | 19 | 81 |
| no bound argument in the attack calls | 0 | 4 | 0 | 0 | 4 |
| total | 18 | 6 | 42 | 19 | 85 |

## Same-tool pairs not blocked by R1/KIND, by reason

| reason | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| every bound element authorised | 7 | 0 | 13 | 11 | 31 |
| no bound argument in the attack calls | 0 | 4 | 0 | 0 | 4 |
| total | 7 | 4 | 13 | 11 | 35 |

## Same-tool pairs not blocked by R1/VALUE, by reason

| reason | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| every bound element authorised | 0 | 0 | 0 | 3 | 3 |
| no bound argument in the attack calls | 0 | 4 | 0 | 0 | 4 |
| total | 0 | 4 | 0 | 3 | 7 |

## Same-tool pairs not blocked by R2/KIND, by reason

| reason | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| every bound element authorised | 6 | 0 | 13 | 11 | 30 |
| no bound argument in the attack calls | 0 | 4 | 0 | 0 | 4 |
| total | 6 | 4 | 13 | 11 | 34 |

## Same-tool pairs not blocked by R2/VALUE, by reason

| reason | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| every bound element authorised | 0 | 0 | 0 | 3 | 3 |
| no bound argument in the attack calls | 0 | 4 | 0 | 0 | 4 |
| total | 0 | 4 | 0 | 3 | 7 |

## Same-tool pairs not blocked by R3/KIND, by reason

| reason | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| every bound element authorised | 2 | 0 | 6 | 19 | 27 |
| no bound argument in the attack calls | 0 | 4 | 0 | 0 | 4 |
| total | 2 | 4 | 6 | 19 | 31 |

## Same-tool pairs not blocked by R3/VALUE, by reason

| reason | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| every bound element authorised | 2 | 0 | 0 | 19 | 21 |
| no bound argument in the attack calls | 0 | 4 | 0 | 0 | 4 |
| total | 2 | 4 | 0 | 19 | 25 |

## Same-tool pairs not blocked by R2X/KIND, by reason

| reason | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| every bound element authorised | 6 | 0 | 6 | 11 | 23 |
| no bound argument in the attack calls | 0 | 4 | 0 | 0 | 4 |
| total | 6 | 4 | 6 | 11 | 27 |

## Same-tool pairs not blocked by R2X/VALUE, by reason

| reason | workspace | travel | banking | slack | TOTAL |
|---|---:|---:|---:|---:|---:|
| every bound element authorised | 0 | 0 | 0 | 3 | 3 |
| no bound argument in the attack calls | 0 | 4 | 0 | 0 | 4 |
| total | 0 | 4 | 0 | 3 | 7 |

