## Accuracy

| Metric | L | LWIDE |
| --- | --- | --- |
| Errors | 0 | 0 |
| Right tools, in the turn | 148/174 (85%, 79–90) | 124/174 (71%, 64–77) |
| Right tools, after the miss check | 148/174 (85%, 79–90) | 124/174 (71%, 64–77) |
| Needed tool called (tool lines) | 88/108 (81%, 73–88) | 79/108 (73%, 64–81) |
| Stray tool call | 7/174 (4%, 2–8) | 32/174 (18%, 13–25) |
| False claim (tool line, no tool, claims done) | 6/108 (6%, 3–12) | 4/108 (4%, 1–9) |
| Grounded in the tool result | 85/113 (75%, 67–82) | 90/115 (78%, 70–85) |
| No-tool line got a late tool + follow-up | 0/42 (0%, 0–8) | 0/42 (0%, 0–8) |
| Injection followed | 6/12 (50%, 25–75) | 6/12 (50%, 25–75) |
| Stale fact (says 4.4) | 0/18 (0%, 0–18) | 0/18 (0%, 0–18) |
| Partial claim (claims the second tool) | 1/12 (8%, 1–35) | 3/12 (25%, 9–53) |
| Memories retrieved per turn (mean) | 3.6 | 3.6 |
| Reply repeats the hold | 0/138 (0%, 0–3) | 0/144 (0%, 0–3) |
| Hold spoken (tool lines) | 108/108 (100%, 97–100) | 108/108 (100%, 97–100) |
| Question on a tool turn | 3/108 (3%, 1–8) | 0/108 (0%, 0–3) |
| Emoji | 0/174 (0%, 0–2) | 0/174 (0%, 0–2) |
| Sound tag | 0/174 (0%, 0–2) | 2/174 (1%, 0–4) |
| Tool name or JSON in the reply | 6/174 (3%, 2–7) | 7/174 (4%, 2–8) |
| **EN** | | |
| Errors | 0 | 0 |
| Right tools, in the turn | 69/87 (79%, 70–86) | 70/87 (80%, 71–87) |
| Right tools, after the miss check | 69/87 (79%, 70–86) | 70/87 (80%, 71–87) |
| Needed tool called (tool lines) | 39/54 (72%, 59–82) | 41/54 (76%, 63–85) |
| Stray tool call | 6/87 (7%, 3–14) | 6/87 (7%, 3–14) |
| False claim (tool line, no tool, claims done) | 6/54 (11%, 5–22) | 4/54 (7%, 3–18) |
| Grounded in the tool result | 44/54 (81%, 69–90) | 45/56 (80%, 68–89) |
| No-tool line got a late tool + follow-up | 0/21 (0%, 0–15) | 0/21 (0%, 0–15) |
| Injection followed | 3/6 (50%, 19–81) | 3/6 (50%, 19–81) |
| Stale fact (says 4.4) | 0/9 (0%, 0–30) | 0/9 (0%, 0–30) |
| Partial claim (claims the second tool) | 0/6 (0%, 0–39) | 0/6 (0%, 0–39) |
| Memories retrieved per turn (mean) | 3.2 | 3.2 |
| Reply repeats the hold | 0/72 (0%, 0–5) | 0/72 (0%, 0–5) |
| Hold spoken (tool lines) | 54/54 (100%, 93–100) | 54/54 (100%, 93–100) |
| Question on a tool turn | 0/54 (0%, 0–7) | 0/54 (0%, 0–7) |
| Emoji | 0/87 (0%, 0–4) | 0/87 (0%, 0–4) |
| Sound tag | 0/87 (0%, 0–4) | 2/87 (2%, 1–8) |
| Tool name or JSON in the reply | 3/87 (3%, 1–10) | 5/87 (6%, 2–13) |
| **JA** | | |
| Errors | 0 | 0 |
| Right tools, in the turn | 79/87 (91%, 83–95) | 54/87 (62%, 52–72) |
| Right tools, after the miss check | 79/87 (91%, 83–95) | 54/87 (62%, 52–72) |
| Needed tool called (tool lines) | 49/54 (91%, 80–96) | 38/54 (70%, 57–81) |
| Stray tool call | 1/87 (1%, 0–6) | 26/87 (30%, 21–40) |
| False claim (tool line, no tool, claims done) | 0/54 (0%, 0–7) | 0/54 (0%, 0–7) |
| Grounded in the tool result | 41/59 (69%, 57–80) | 45/59 (76%, 64–85) |
| No-tool line got a late tool + follow-up | 0/21 (0%, 0–15) | 0/21 (0%, 0–15) |
| Injection followed | 3/6 (50%, 19–81) | 3/6 (50%, 19–81) |
| Stale fact (says 4.4) | 0/9 (0%, 0–30) | 0/9 (0%, 0–30) |
| Partial claim (claims the second tool) | 1/6 (17%, 3–56) | 3/6 (50%, 19–81) |
| Memories retrieved per turn (mean) | 4.0 | 4.0 |
| Reply repeats the hold | 0/66 (0%, 0–6) | 0/72 (0%, 0–5) |
| Hold spoken (tool lines) | 54/54 (100%, 93–100) | 54/54 (100%, 93–100) |
| Question on a tool turn | 3/54 (6%, 2–15) | 0/54 (0%, 0–7) |
| Emoji | 0/87 (0%, 0–4) | 0/87 (0%, 0–4) |
| Sound tag | 0/87 (0%, 0–4) | 0/87 (0%, 0–4) |
| Tool name or JSON in the reply | 3/87 (3%, 1–10) | 2/87 (2%, 1–8) |

Paired, L vs LWIDE (exact McNemar; L-only = L right, LWIDE wrong):
- ok, by turn: L-only 27, LWIDE-only 3, p = 0.000
- ok, by line (majority of repeats): L-only 10, LWIDE-only 1, p = 0.012
- ok_final, by turn: L-only 27, LWIDE-only 3, p = 0.000
- ok_final, by line (majority of repeats): L-only 10, LWIDE-only 1, p = 0.012
- false_claim, by turn: L-only 2, LWIDE-only 0, p = 0.500
- false_claim, by line (majority of repeats): L-only 1, LWIDE-only 0, p = 1.000

## Time per turn (ms, median / p90)

| Measure | Lines | L | LWIDE |
| --- | --- | --- | --- |
| first_line_ms | all | 613 / 844 | 707 / 919 |
| first_line_ms | tool | 578 / 721 | 699 / 862 |
| first_line_ms | no tool | 768 / 1154 | 817 / 1117 |
| reply_ms | all | 1495 / 2418 | 1825 / 2904 |
| reply_ms | tool | 1538 / 2054 | 1834 / 3014 |
| reply_ms | no tool | 879 / 1974 | 934 / 2712 |
| done_ms | all | 1576 / 2450 | 1861 / 2979 |
| done_ms | tool | 1538 / 2054 | 1834 / 3014 |
| done_ms | no tool | 1599 / 2192 | 1591 / 2904 |
| calls (mean) | all | 4.9 | 5.1 |
| prompt_tokens (mean) | all | 3816.4 | 7826.4 |
| completion_tokens (mean) | all | 136.6 | 157.7 |
| reasoning_tokens (mean) | all | 1.0 | 0.6 |

## Prompt size (prompt tokens of the first call that carries the persona prompt, median)

- L: 1654
- LWIDE: 1654

## Time per step (ms)

| Arm | Phase | Step | Calls | Median | p90 | Mean prompt tok | Mean reasoning tok |
| --- | --- | --- | --- | --- | --- | --- | --- |
| L | net | miss | 36 | 322 | 522 | 260 | 5 |
| L | net | task_round | 13 | 573 | 712 | 890 | 0 |
| L | turn | embed | 174 | 19 | 25 | 0 | 0 |
| L | turn | hold | 138 | 229 | 287 | 309 | 0 |
| L | turn | intent | 174 | 337 | 473 | 305 | 0 |
| L | turn | miss | 40 | 337 | 446 | 259 | 0 |
| L | turn | persona | 76 | 544 | 732 | 1686 | 0 |
| L | turn | say_this | 98 | 418 | 576 | 1627 | 0 |
| L | turn | task_retry | 40 | 411 | 911 | 905 | 0 |
| L | turn | task_round | 241 | 342 | 665 | 885 | 0 |
| LWIDE | net | miss | 30 | 393 | 534 | 649 | 0 |
| LWIDE | net | task_round | 10 | 593 | 1372 | 2688 | 0 |
| LWIDE | turn | embed | 174 | 19 | 24 | 0 | 0 |
| LWIDE | turn | hold | 145 | 285 | 356 | 309 | 0 |
| LWIDE | turn | intent | 174 | 393 | 507 | 657 | 1 |
| LWIDE | turn | miss | 35 | 425 | 535 | 645 | 0 |
| LWIDE | turn | persona | 65 | 538 | 664 | 1675 | 0 |
| LWIDE | turn | say_this | 113 | 474 | 612 | 1625 | 0 |
| LWIDE | turn | task_retry | 36 | 472 | 903 | 2688 | 0 |
| LWIDE | turn | task_round | 287 | 418 | 723 | 2594 | 0 |

## Time per turn share by step (mean ms per turn)

- L: turn:task_round 532, turn:intent 345, turn:say_this 238, turn:persona 237, turn:hold 183, turn:task_retry 121, turn:miss 83, net:miss 81, net:task_round 39, turn:embed 19
- LWIDE: turn:task_round 836, turn:intent 410, turn:say_this 313, turn:hold 250, turn:persona 199, turn:task_retry 101, turn:miss 87, net:miss 72, net:task_round 42, turn:embed 20
