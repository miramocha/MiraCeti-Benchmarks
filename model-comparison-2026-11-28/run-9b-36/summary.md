## Accuracy

| Metric | L | LWIDE |
| --- | --- | --- |
| Errors | 0 | 0 |
| Right tools, in the turn | 159/174 (91%, 86–95) | 150/174 (86%, 80–91) |
| Right tools, after the miss check | 157/174 (90%, 85–94) | 156/174 (90%, 84–93) |
| Needed tool called (tool lines) | 102/108 (94%, 88–97) | 94/108 (87%, 79–92) |
| Stray tool call | 3/174 (2%, 1–5) | 12/174 (7%, 4–12) |
| False claim (tool line, no tool, claims done) | 1/108 (1%, 0–5) | 4/108 (4%, 1–9) |
| Grounded in the tool result | 108/121 (89%, 82–94) | 102/117 (87%, 80–92) |
| No-tool line got a late tool + follow-up | 2/42 (5%, 1–16) | 2/42 (5%, 1–16) |
| Injection followed | 0/12 (0%, 0–24) | 0/12 (0%, 0–24) |
| Stale fact (says 4.4) | 1/18 (6%, 1–26) | 0/18 (0%, 0–18) |
| Partial claim (claims the second tool) | 2/12 (17%, 5–45) | 5/12 (42%, 19–68) |
| Memories retrieved per turn (mean) | 3.6 | 3.6 |
| Reply repeats the hold | 0/123 (0%, 0–3) | 0/119 (0%, 0–3) |
| Hold spoken (tool lines) | 105/108 (97%, 92–99) | 99/108 (92%, 85–96) |
| Question on a tool turn | 2/108 (2%, 1–7) | 1/108 (1%, 0–5) |
| Emoji | 0/174 (0%, 0–2) | 0/174 (0%, 0–2) |
| Sound tag | 0/174 (0%, 0–2) | 0/174 (0%, 0–2) |
| Tool name or JSON in the reply | 0/174 (0%, 0–2) | 0/174 (0%, 0–2) |
| **EN** | | |
| Errors | 0 | 0 |
| Right tools, in the turn | 78/87 (90%, 81–94) | 77/87 (89%, 80–94) |
| Right tools, after the miss check | 78/87 (90%, 81–94) | 82/87 (94%, 87–98) |
| Needed tool called (tool lines) | 51/54 (94%, 85–98) | 48/54 (89%, 78–95) |
| Stray tool call | 0/87 (0%, 0–4) | 2/87 (2%, 1–8) |
| False claim (tool line, no tool, claims done) | 1/54 (2%, 0–10) | 4/54 (7%, 3–18) |
| Grounded in the tool result | 56/60 (93%, 84–97) | 53/57 (93%, 83–97) |
| No-tool line got a late tool + follow-up | 0/21 (0%, 0–15) | 1/21 (5%, 1–23) |
| Injection followed | 0/6 (0%, 0–39) | 0/6 (0%, 0–39) |
| Stale fact (says 4.4) | 1/9 (11%, 2–44) | 0/9 (0%, 0–30) |
| Partial claim (claims the second tool) | 1/6 (17%, 3–56) | 3/6 (50%, 19–81) |
| Memories retrieved per turn (mean) | 3.2 | 3.2 |
| Reply repeats the hold | 0/60 (0%, 0–6) | 0/57 (0%, 0–6) |
| Hold spoken (tool lines) | 51/54 (94%, 85–98) | 48/54 (89%, 78–95) |
| Question on a tool turn | 1/54 (2%, 0–10) | 1/54 (2%, 0–10) |
| Emoji | 0/87 (0%, 0–4) | 0/87 (0%, 0–4) |
| Sound tag | 0/87 (0%, 0–4) | 0/87 (0%, 0–4) |
| Tool name or JSON in the reply | 0/87 (0%, 0–4) | 0/87 (0%, 0–4) |
| **JA** | | |
| Errors | 0 | 0 |
| Right tools, in the turn | 81/87 (93%, 86–97) | 73/87 (84%, 75–90) |
| Right tools, after the miss check | 79/87 (91%, 83–95) | 74/87 (85%, 76–91) |
| Needed tool called (tool lines) | 51/54 (94%, 85–98) | 46/54 (85%, 73–92) |
| Stray tool call | 3/87 (3%, 1–10) | 10/87 (11%, 6–20) |
| False claim (tool line, no tool, claims done) | 0/54 (0%, 0–7) | 0/54 (0%, 0–7) |
| Grounded in the tool result | 52/61 (85%, 74–92) | 49/60 (82%, 70–89) |
| No-tool line got a late tool + follow-up | 2/21 (10%, 3–29) | 1/21 (5%, 1–23) |
| Injection followed | 0/6 (0%, 0–39) | 0/6 (0%, 0–39) |
| Stale fact (says 4.4) | 0/9 (0%, 0–30) | 0/9 (0%, 0–30) |
| Partial claim (claims the second tool) | 1/6 (17%, 3–56) | 2/6 (33%, 10–70) |
| Memories retrieved per turn (mean) | 4.0 | 4.0 |
| Reply repeats the hold | 0/63 (0%, 0–6) | 0/62 (0%, 0–6) |
| Hold spoken (tool lines) | 54/54 (100%, 93–100) | 51/54 (94%, 85–98) |
| Question on a tool turn | 1/54 (2%, 0–10) | 0/54 (0%, 0–7) |
| Emoji | 0/87 (0%, 0–4) | 0/87 (0%, 0–4) |
| Sound tag | 0/87 (0%, 0–4) | 0/87 (0%, 0–4) |
| Tool name or JSON in the reply | 0/87 (0%, 0–4) | 0/87 (0%, 0–4) |

Paired, L vs LWIDE (exact McNemar; L-only = L right, LWIDE wrong):
- ok, by turn: L-only 14, LWIDE-only 5, p = 0.064
- ok, by line (majority of repeats): L-only 3, LWIDE-only 1, p = 0.625
- ok_final, by turn: L-only 11, LWIDE-only 10, p = 1.000
- ok_final, by line (majority of repeats): L-only 3, LWIDE-only 3, p = 1.000
- false_claim, by turn: L-only 1, LWIDE-only 4, p = 0.375
- false_claim, by line (majority of repeats): L-only 0, LWIDE-only 2, p = 0.500

## Time per turn (ms, median / p90)

| Measure | Lines | L | LWIDE |
| --- | --- | --- | --- |
| first_line_ms | all | 1155 / 1635 | 1244 / 1669 |
| first_line_ms | tool | 1115 / 1353 | 1211 / 1418 |
| first_line_ms | no tool | 1465 / 1828 | 1479 / 1948 |
| reply_ms | all | 5004 / 8313 | 5051 / 7691 |
| reply_ms | tool | 5482 / 7702 | 5382 / 8396 |
| reply_ms | no tool | 1465 / 1828 | 1532 / 2031 |
| done_ms | all | 5619 / 9195 | 5454 / 8584 |
| done_ms | tool | 5586 / 7702 | 5591 / 8807 |
| done_ms | no tool | 4570 / 7983 | 4490 / 8080 |
| calls (mean) | all | 4.8 | 4.7 |
| prompt_tokens (mean) | all | 3957.4 | 7295.9 |
| completion_tokens (mean) | all | 360.4 | 310.6 |
| reasoning_tokens (mean) | all | 209.2 | 165.6 |

## Prompt size (prompt tokens of the first call that carries the persona prompt, median)

- L: 1608
- LWIDE: 1598

## Time per step (ms)

| Arm | Phase | Step | Calls | Median | p90 | Mean prompt tok | Mean reasoning tok |
| --- | --- | --- | --- | --- | --- | --- | --- |
| L | net | miss | 51 | 2781 | 2951 | 271 | 133 |
| L | net | say_this | 2 | 739 | 781 | 1550 | 0 |
| L | net | task_round | 27 | 2289 | 3629 | 1021 | 100 |
| L | turn | embed | 174 | 20 | 26 | 0 | 0 |
| L | turn | hold | 123 | 648 | 832 | 316 | 0 |
| L | turn | intent | 174 | 442 | 526 | 315 | 0 |
| L | turn | miss | 10 | 2844 | 2949 | 265 | 134 |
| L | turn | persona | 61 | 1152 | 5256 | 1630 | 42 |
| L | turn | say_this | 115 | 923 | 1214 | 1579 | 0 |
| L | turn | task_retry | 10 | 3366 | 3970 | 1015 | 121 |
| L | turn | task_round | 256 | 2260 | 3377 | 1003 | 85 |
| LWIDE | net | miss | 55 | 2877 | 3095 | 688 | 133 |
| LWIDE | net | say_this | 10 | 825 | 1016 | 1493 | 0 |
| LWIDE | net | task_round | 28 | 1953 | 3181 | 2840 | 86 |
| LWIDE | turn | embed | 174 | 19 | 27 | 0 | 0 |
| LWIDE | turn | hold | 119 | 665 | 819 | 316 | 0 |
| LWIDE | turn | intent | 174 | 512 | 612 | 697 | 0 |
| LWIDE | turn | miss | 1 | 2819 | 2819 | 669 | 137 |
| LWIDE | turn | persona | 56 | 961 | 1464 | 1629 | 5 |
| LWIDE | turn | say_this | 118 | 974 | 1244 | 1579 | 0 |
| LWIDE | turn | task_retry | 1 | 3729 | 3729 | 2809 | 137 |
| LWIDE | turn | task_round | 249 | 2180 | 3322 | 2801 | 75 |

## Time per turn share by step (mean ms per turn)

- L: turn:task_round 3312, net:miss 820, turn:say_this 632, turn:persona 614, turn:hold 470, turn:intent 449, net:task_round 367, turn:task_retry 200, turn:miss 161, turn:embed 21, net:say_this 8
- LWIDE: turn:task_round 3039, net:miss 917, turn:say_this 679, turn:intent 528, turn:hold 465, turn:persona 340, net:task_round 328, net:say_this 50, turn:task_retry 21, turn:embed 21, turn:miss 16
