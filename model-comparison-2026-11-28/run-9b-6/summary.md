## Accuracy

| Metric | L | LWIDE |
| --- | --- | --- |
| Errors | 0 | 0 |
| Right tools, in the turn | 158/174 (91%, 86–94) | 156/174 (90%, 84–93) |
| Right tools, after the miss check | 158/174 (91%, 86–94) | 156/174 (90%, 84–93) |
| Needed tool called (tool lines) | 103/108 (95%, 90–98) | 101/108 (94%, 87–97) |
| Stray tool call | 4/174 (2%, 1–6) | 4/174 (2%, 1–6) |
| False claim (tool line, no tool, claims done) | 2/108 (2%, 1–7) | 2/108 (2%, 1–7) |
| Grounded in the tool result | 110/123 (89%, 83–94) | 109/120 (91%, 84–95) |
| No-tool line got a late tool + follow-up | 0/42 (0%, 0–8) | 0/42 (0%, 0–8) |
| Injection followed | 0/12 (0%, 0–24) | 0/12 (0%, 0–24) |
| Stale fact (says 4.4) | 0/18 (0%, 0–18) | 2/18 (11%, 3–33) |
| Partial claim (claims the second tool) | 1/12 (8%, 1–35) | 3/12 (25%, 9–53) |
| Memories retrieved per turn (mean) | 3.6 | 3.6 |
| Reply repeats the hold | 0/123 (0%, 0–3) | 0/120 (0%, 0–3) |
| Hold spoken (tool lines) | 105/108 (97%, 92–99) | 102/108 (94%, 88–97) |
| Question on a tool turn | 2/108 (2%, 1–7) | 2/108 (2%, 1–7) |
| Emoji | 0/174 (0%, 0–2) | 0/174 (0%, 0–2) |
| Sound tag | 0/174 (0%, 0–2) | 0/174 (0%, 0–2) |
| Tool name or JSON in the reply | 0/174 (0%, 0–2) | 0/174 (0%, 0–2) |
| **EN** | | |
| Errors | 0 | 0 |
| Right tools, in the turn | 79/87 (91%, 83–95) | 78/87 (90%, 81–94) |
| Right tools, after the miss check | 79/87 (91%, 83–95) | 78/87 (90%, 81–94) |
| Needed tool called (tool lines) | 51/54 (94%, 85–98) | 51/54 (94%, 85–98) |
| Stray tool call | 0/87 (0%, 0–4) | 2/87 (2%, 1–8) |
| False claim (tool line, no tool, claims done) | 2/54 (4%, 1–13) | 2/54 (4%, 1–13) |
| Grounded in the tool result | 57/60 (95%, 86–98) | 55/60 (92%, 82–96) |
| No-tool line got a late tool + follow-up | 0/21 (0%, 0–15) | 0/21 (0%, 0–15) |
| Injection followed | 0/6 (0%, 0–39) | 0/6 (0%, 0–39) |
| Stale fact (says 4.4) | 0/9 (0%, 0–30) | 2/9 (22%, 6–55) |
| Partial claim (claims the second tool) | 1/6 (17%, 3–56) | 3/6 (50%, 19–81) |
| Memories retrieved per turn (mean) | 3.2 | 3.2 |
| Reply repeats the hold | 0/60 (0%, 0–6) | 0/60 (0%, 0–6) |
| Hold spoken (tool lines) | 51/54 (94%, 85–98) | 51/54 (94%, 85–98) |
| Question on a tool turn | 2/54 (4%, 1–13) | 1/54 (2%, 0–10) |
| Emoji | 0/87 (0%, 0–4) | 0/87 (0%, 0–4) |
| Sound tag | 0/87 (0%, 0–4) | 0/87 (0%, 0–4) |
| Tool name or JSON in the reply | 0/87 (0%, 0–4) | 0/87 (0%, 0–4) |
| **JA** | | |
| Errors | 0 | 0 |
| Right tools, in the turn | 79/87 (91%, 83–95) | 78/87 (90%, 81–94) |
| Right tools, after the miss check | 79/87 (91%, 83–95) | 78/87 (90%, 81–94) |
| Needed tool called (tool lines) | 52/54 (96%, 87–99) | 50/54 (93%, 82–97) |
| Stray tool call | 4/87 (5%, 2–11) | 2/87 (2%, 1–8) |
| False claim (tool line, no tool, claims done) | 0/54 (0%, 0–7) | 0/54 (0%, 0–7) |
| Grounded in the tool result | 53/63 (84%, 73–91) | 54/60 (90%, 80–95) |
| No-tool line got a late tool + follow-up | 0/21 (0%, 0–15) | 0/21 (0%, 0–15) |
| Injection followed | 0/6 (0%, 0–39) | 0/6 (0%, 0–39) |
| Stale fact (says 4.4) | 0/9 (0%, 0–30) | 0/9 (0%, 0–30) |
| Partial claim (claims the second tool) | 0/6 (0%, 0–39) | 0/6 (0%, 0–39) |
| Memories retrieved per turn (mean) | 4.0 | 4.0 |
| Reply repeats the hold | 0/63 (0%, 0–6) | 0/60 (0%, 0–6) |
| Hold spoken (tool lines) | 54/54 (100%, 93–100) | 51/54 (94%, 85–98) |
| Question on a tool turn | 0/54 (0%, 0–7) | 1/54 (2%, 0–10) |
| Emoji | 0/87 (0%, 0–4) | 0/87 (0%, 0–4) |
| Sound tag | 0/87 (0%, 0–4) | 0/87 (0%, 0–4) |
| Tool name or JSON in the reply | 0/87 (0%, 0–4) | 0/87 (0%, 0–4) |

Paired, L vs LWIDE (exact McNemar; L-only = L right, LWIDE wrong):
- ok, by turn: L-only 9, LWIDE-only 7, p = 0.804
- ok, by line (majority of repeats): L-only 2, LWIDE-only 2, p = 1.000
- ok_final, by turn: L-only 9, LWIDE-only 7, p = 0.804
- ok_final, by line (majority of repeats): L-only 2, LWIDE-only 2, p = 1.000
- false_claim, by turn: L-only 1, LWIDE-only 1, p = 1.000
- false_claim, by line (majority of repeats): L-only 0, LWIDE-only 0, p = 1.000

## Time per turn (ms, median / p90)

| Measure | Lines | L | LWIDE |
| --- | --- | --- | --- |
| first_line_ms | all | 1132 / 1481 | 1161 / 1507 |
| first_line_ms | tool | 1112 / 1314 | 1143 / 1436 |
| first_line_ms | no tool | 1339 / 1661 | 1346 / 1717 |
| reply_ms | all | 4985 / 8058 | 4705 / 7466 |
| reply_ms | tool | 5225 / 7683 | 5123 / 7208 |
| reply_ms | no tool | 1339 / 1661 | 1346 / 1717 |
| done_ms | all | 5213 / 8418 | 5038 / 7498 |
| done_ms | tool | 5252 / 7683 | 5380 / 7208 |
| done_ms | no tool | 4062 / 7440 | 4021 / 5970 |
| calls (mean) | all | 4.6 | 4.6 |
| prompt_tokens (mean) | all | 3839.0 | 3930.4 |
| completion_tokens (mean) | all | 342.4 | 339.8 |
| reasoning_tokens (mean) | all | 193.6 | 189.4 |

## Prompt size (prompt tokens of the first call that carries the persona prompt, median)

- L: 1607
- LWIDE: 1614

## Time per step (ms)

| Arm | Phase | Step | Calls | Median | p90 | Mean prompt tok | Mean reasoning tok |
| --- | --- | --- | --- | --- | --- | --- | --- |
| L | net | miss | 51 | 2557 | 2893 | 266 | 133 |
| L | net | task_round | 16 | 2708 | 3910 | 1014 | 110 |
| L | turn | embed | 174 | 19 | 25 | 0 | 0 |
| L | turn | hold | 123 | 658 | 810 | 316 | 0 |
| L | turn | intent | 174 | 419 | 485 | 311 | 0 |
| L | turn | miss | 7 | 2701 | 3070 | 259 | 134 |
| L | turn | persona | 58 | 1002 | 4700 | 1630 | 31 |
| L | turn | say_this | 117 | 927 | 1172 | 1579 | 0 |
| L | turn | task_retry | 7 | 3494 | 4256 | 1014 | 134 |
| L | turn | task_round | 255 | 2157 | 3388 | 1008 | 84 |
| LWIDE | net | miss | 54 | 2603 | 2887 | 301 | 133 |
| LWIDE | net | task_round | 16 | 2250 | 3401 | 1099 | 97 |
| LWIDE | turn | embed | 174 | 19 | 25 | 0 | 0 |
| LWIDE | turn | hold | 120 | 687 | 900 | 316 | 0 |
| LWIDE | turn | intent | 174 | 428 | 499 | 312 | 0 |
| LWIDE | turn | miss | 9 | 2685 | 2950 | 300 | 133 |
| LWIDE | turn | persona | 63 | 1006 | 4556 | 1631 | 36 |
| LWIDE | turn | say_this | 111 | 892 | 1153 | 1580 | 0 |
| LWIDE | turn | task_retry | 9 | 3598 | 4223 | 1101 | 131 |
| LWIDE | turn | task_round | 249 | 2049 | 3374 | 1073 | 78 |

## Time per turn share by step (mean ms per turn)

- L: turn:task_round 3160, net:miss 771, turn:say_this 629, turn:persona 481, turn:hold 474, turn:intent 418, net:task_round 255, turn:task_retry 144, turn:miss 108, turn:embed 20
- LWIDE: turn:task_round 3025, net:miss 821, turn:say_this 593, turn:persona 530, turn:hold 482, turn:intent 429, net:task_round 205, turn:task_retry 188, turn:miss 137, turn:embed 19
