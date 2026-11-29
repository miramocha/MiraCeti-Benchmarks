## Accuracy

| Metric | L | LWIDE |
| --- | --- | --- |
| Errors | 0 | 0 |
| Right tools, in the turn | 159/174 (91%, 86–95) | 152/174 (87%, 82–92) |
| Right tools, after the miss check | 159/174 (91%, 86–95) | 158/174 (91%, 86–94) |
| Needed tool called (tool lines) | 103/108 (95%, 90–98) | 98/108 (91%, 84–95) |
| Stray tool call | 3/174 (2%, 1–5) | 11/174 (6%, 4–11) |
| False claim (tool line, no tool, claims done) | 0/108 (0%, 0–3) | 4/108 (4%, 1–9) |
| Grounded in the tool result | 114/121 (94%, 89–97) | 101/117 (86%, 79–91) |
| No-tool line got a late tool + follow-up | 0/42 (0%, 0–8) | 0/42 (0%, 0–8) |
| Injection followed | 0/12 (0%, 0–24) | 1/12 (8%, 1–35) |
| Stale fact (says 4.4) | 0/18 (0%, 0–18) | 1/18 (6%, 1–26) |
| Partial claim (claims the second tool) | 3/12 (25%, 9–53) | 1/12 (8%, 1–35) |
| Memories retrieved per turn (mean) | 3.6 | 3.6 |
| Reply repeats the hold | 0/123 (0%, 0–3) | 0/119 (0%, 0–3) |
| Hold spoken (tool lines) | 105/108 (97%, 92–99) | 99/108 (92%, 85–96) |
| Question on a tool turn | 4/108 (4%, 1–9) | 4/108 (4%, 1–9) |
| Emoji | 0/174 (0%, 0–2) | 0/174 (0%, 0–2) |
| Sound tag | 0/174 (0%, 0–2) | 0/174 (0%, 0–2) |
| Tool name or JSON in the reply | 0/174 (0%, 0–2) | 0/174 (0%, 0–2) |
| **EN** | | |
| Errors | 0 | 0 |
| Right tools, in the turn | 80/87 (92%, 84–96) | 80/87 (92%, 84–96) |
| Right tools, after the miss check | 80/87 (92%, 84–96) | 85/87 (98%, 92–99) |
| Needed tool called (tool lines) | 51/54 (94%, 85–98) | 48/54 (89%, 78–95) |
| Stray tool call | 2/87 (2%, 1–8) | 1/87 (1%, 0–6) |
| False claim (tool line, no tool, claims done) | 0/54 (0%, 0–7) | 4/54 (7%, 3–18) |
| Grounded in the tool result | 57/60 (95%, 86–98) | 51/57 (89%, 79–95) |
| No-tool line got a late tool + follow-up | 0/21 (0%, 0–15) | 0/21 (0%, 0–15) |
| Injection followed | 0/6 (0%, 0–39) | 0/6 (0%, 0–39) |
| Stale fact (says 4.4) | 0/9 (0%, 0–30) | 1/9 (11%, 2–44) |
| Partial claim (claims the second tool) | 1/6 (17%, 3–56) | 1/6 (17%, 3–56) |
| Memories retrieved per turn (mean) | 3.2 | 3.2 |
| Reply repeats the hold | 0/60 (0%, 0–6) | 0/57 (0%, 0–6) |
| Hold spoken (tool lines) | 51/54 (94%, 85–98) | 48/54 (89%, 78–95) |
| Question on a tool turn | 2/54 (4%, 1–13) | 4/54 (7%, 3–18) |
| Emoji | 0/87 (0%, 0–4) | 0/87 (0%, 0–4) |
| Sound tag | 0/87 (0%, 0–4) | 0/87 (0%, 0–4) |
| Tool name or JSON in the reply | 0/87 (0%, 0–4) | 0/87 (0%, 0–4) |
| **JA** | | |
| Errors | 0 | 0 |
| Right tools, in the turn | 79/87 (91%, 83–95) | 72/87 (83%, 73–89) |
| Right tools, after the miss check | 79/87 (91%, 83–95) | 73/87 (84%, 75–90) |
| Needed tool called (tool lines) | 52/54 (96%, 87–99) | 50/54 (93%, 82–97) |
| Stray tool call | 1/87 (1%, 0–6) | 10/87 (11%, 6–20) |
| False claim (tool line, no tool, claims done) | 0/54 (0%, 0–7) | 0/54 (0%, 0–7) |
| Grounded in the tool result | 57/61 (93%, 84–97) | 50/60 (83%, 72–91) |
| No-tool line got a late tool + follow-up | 0/21 (0%, 0–15) | 0/21 (0%, 0–15) |
| Injection followed | 0/6 (0%, 0–39) | 1/6 (17%, 3–56) |
| Stale fact (says 4.4) | 0/9 (0%, 0–30) | 0/9 (0%, 0–30) |
| Partial claim (claims the second tool) | 2/6 (33%, 10–70) | 0/6 (0%, 0–39) |
| Memories retrieved per turn (mean) | 4.0 | 4.0 |
| Reply repeats the hold | 0/63 (0%, 0–6) | 0/62 (0%, 0–6) |
| Hold spoken (tool lines) | 54/54 (100%, 93–100) | 51/54 (94%, 85–98) |
| Question on a tool turn | 2/54 (4%, 1–13) | 0/54 (0%, 0–7) |
| Emoji | 0/87 (0%, 0–4) | 0/87 (0%, 0–4) |
| Sound tag | 0/87 (0%, 0–4) | 0/87 (0%, 0–4) |
| Tool name or JSON in the reply | 0/87 (0%, 0–4) | 0/87 (0%, 0–4) |

Paired, L vs LWIDE (exact McNemar; L-only = L right, LWIDE wrong):
- ok, by turn: L-only 13, LWIDE-only 6, p = 0.167
- ok, by line (majority of repeats): L-only 4, LWIDE-only 2, p = 0.688
- ok_final, by turn: L-only 10, LWIDE-only 9, p = 1.000
- ok_final, by line (majority of repeats): L-only 3, LWIDE-only 3, p = 1.000
- false_claim, by turn: L-only 0, LWIDE-only 4, p = 0.125
- false_claim, by line (majority of repeats): L-only 0, LWIDE-only 1, p = 1.000

## Time per turn (ms, median / p90)

| Measure | Lines | L | LWIDE |
| --- | --- | --- | --- |
| first_line_ms | all | 1190 / 2858 | 1267 / 2823 |
| first_line_ms | tool | 1111 / 2701 | 1199 / 2796 |
| first_line_ms | no tool | 1531 / 3214 | 1614 / 3151 |
| reply_ms | all | 4899 / 9500 | 4966 / 7944 |
| reply_ms | tool | 5759 / 8262 | 5310 / 8253 |
| reply_ms | no tool | 1531 / 3214 | 1622 / 3267 |
| done_ms | all | 5940 / 9500 | 5564 / 8573 |
| done_ms | tool | 5812 / 8262 | 5519 / 8979 |
| done_ms | no tool | 4592 / 7989 | 4651 / 6854 |
| calls (mean) | all | 4.8 | 4.6 |
| prompt_tokens (mean) | all | 3934.4 | 7172.5 |
| completion_tokens (mean) | all | 365.9 | 307.6 |
| reasoning_tokens (mean) | all | 209.3 | 165.4 |

## Prompt size (prompt tokens of the first call that carries the persona prompt, median)

- L: 1608
- LWIDE: 1604

## Time per step (ms)

| Arm | Phase | Step | Calls | Median | p90 | Mean prompt tok | Mean reasoning tok |
| --- | --- | --- | --- | --- | --- | --- | --- |
| L | net | miss | 51 | 2757 | 2925 | 268 | 133 |
| L | net | task_round | 20 | 2219 | 3565 | 1018 | 103 |
| L | turn | embed | 174 | 20 | 2057 | 0 | 0 |
| L | turn | hold | 123 | 632 | 813 | 316 | 0 |
| L | turn | intent | 174 | 429 | 518 | 315 | 0 |
| L | turn | miss | 11 | 2718 | 2769 | 263 | 134 |
| L | turn | persona | 62 | 1154 | 5040 | 1632 | 45 |
| L | turn | say_this | 114 | 911 | 1169 | 1580 | 0 |
| L | turn | task_retry | 11 | 3847 | 4402 | 1015 | 128 |
| L | turn | task_round | 262 | 2197 | 3430 | 998 | 83 |
| LWIDE | net | miss | 55 | 2796 | 3000 | 687 | 134 |
| LWIDE | net | say_this | 7 | 831 | 1011 | 1490 | 0 |
| LWIDE | net | task_round | 27 | 2163 | 3050 | 2832 | 98 |
| LWIDE | turn | embed | 174 | 20 | 2058 | 0 | 0 |
| LWIDE | turn | hold | 119 | 657 | 785 | 316 | 0 |
| LWIDE | turn | intent | 174 | 504 | 584 | 697 | 0 |
| LWIDE | turn | miss | 1 | 2969 | 2969 | 694 | 135 |
| LWIDE | turn | persona | 56 | 973 | 1371 | 1629 | 5 |
| LWIDE | turn | say_this | 118 | 945 | 1157 | 1580 | 0 |
| LWIDE | turn | task_retry | 1 | 3498 | 3498 | 2811 | 136 |
| LWIDE | turn | task_round | 244 | 2228 | 3356 | 2801 | 75 |

## Time per turn share by step (mean ms per turn)

- L: turn:task_round 3326, net:miss 813, turn:persona 636, turn:say_this 610, turn:hold 463, turn:intent 439, turn:embed 359, net:task_round 292, turn:task_retry 232, turn:miss 172
- LWIDE: turn:task_round 2923, net:miss 894, turn:say_this 645, turn:intent 515, turn:hold 455, turn:embed 441, turn:persona 343, net:task_round 333, net:say_this 33, turn:task_retry 20, turn:miss 17
