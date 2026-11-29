## 6 tools

Paired: turns only this model got right / turns only qwen3.5-4b got right, on the same line and repeat (exact McNemar). The three Qwen models ran 3 repeats (174 turns per arm), the rest 1 (58), which meet qwen3.5-4b's repeat 0. The 3-repeat runs' 174 turns are 58 lines × 3 repeats, not independent, so its p-values are optimistic. "Same turns" is qwen3.5-4b on exactly the turns in that row.

| Model | Arm | Turns | Right | Paired vs qwen3.5-4b | False claims | Stray | Fake tool | Repeated call | Intent thought | Slow lookup | First ms (p90) | Done ms (p90) | Done over 10 s | Same turns: first ms (p90) | Same turns: done ms (p90) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen3.5-4b | L | 174 | 165 | — | 0 | 4 | 0 | 9 | 0/174 | 0 | 980 (1,538) | 4,997 (7,291) | 12 | — | — |
| qwen3.5-4b | LWIDE | 174 | 164 | — | 0 | 7 | 0 | 9 | 0/174 | 0 | 999 (1,549) | 4,962 (8,273) | 11 | — | — |
| qwen3.5-4b, repeat 0 | L | 58 | 54 | — | 0 | 1 | 0 | 3 | 0/58 | 0 | 1,026 (1,537) | 4,962 (7,279) | 2 | — | — |
| qwen3.5-4b, repeat 0 | LWIDE | 58 | 55 | — | 0 | 2 | 0 | 2 | 0/58 | 0 | 1,019 (1,526) | 5,013 (8,162) | 2 | — | — |
| qwen3.5-9b | L | 174 | 158 | 5 / 12, p 0.14 | 2 | 4 | 0 | 2 | 0/174 | 0 | 1,132 (1,481) | 5,213 (8,418) | 7 | 980 (1,538) | 4,997 (7,291) |
| qwen3.5-9b | LWIDE | 174 | 156 | 5 / 13, p 0.10 | 2 | 4 | 0 | 1 | 0/174 | 0 | 1,161 (1,507) | 5,038 (7,498) | 12 | 999 (1,549) | 4,962 (8,273) |
| qwen3.5-9b, first run (localhost stall) | L | 174 | 158 | 7 / 14, p 0.19 | 3 | 5 | 0 | 6 | 0/174 | 30 | 1,230 (2,860) | 5,866 (8,901) | 14 | 980 (1,538) | 4,997 (7,291) |
| qwen3.5-9b, first run (localhost stall) | LWIDE | 174 | 158 | 5 / 11, p 0.21 | 1 | 1 | 0 | 0 | 0/174 | 33 | 1,259 (2,914) | 5,480 (9,586) | 14 | 999 (1,549) | 4,962 (8,273) |
| qwen3-4b-2507 | L | 174 | 150 | 4 / 19, p 0.003 | 4 | 6 | 0 | 0 | 0/174 | 0 | 617 (901) | 1,562 (2,764) | 0 | 980 (1,538) | 4,997 (7,291) |
| qwen3-4b-2507 | LWIDE | 174 | 149 | 3 / 18, p 0.001 | 3 | 7 | 0 | 0 | 0/174 | 0 | 652 (890) | 1,599 (2,603) | 0 | 999 (1,549) | 4,962 (8,273) |
| qwen3-4b-2507, first run (localhost, 1 repeat) | L | 58 | 48 | 1 / 7, p 0.07 | 1 | 3 | 0 | 0 | 0/58 | 1 | 709 (943) | 1,601 (3,003) | 0 | 1,026 (1,537) | 4,962 (7,279) |
| qwen3-4b-2507, first run (localhost, 1 repeat) | LWIDE | 58 | 50 | 0 / 5, p 0.06 | 2 | 2 | 0 | 0 | 0/58 | 0 | 682 (916) | 1,724 (2,833) | 0 | 1,019 (1,526) | 5,013 (8,162) |
| bolt (localhost) | L | 58 | 55 | 3 / 2, p 1.00 | 0 | 3 | 0 | 8 | 26/59 | 27 | 2,353 (7,457) | 6,819 (12,398) | 13 | 1,026 (1,537) | 4,962 (7,279) |
| bolt (localhost) | LWIDE | 58 | 55 | 1 / 1, p 1.00 | 0 | 3 | 0 | 7 | 37/58 | 32 | 2,425 (7,439) | 6,944 (13,141) | 11 | 1,019 (1,526) | 5,013 (8,162) |
| bolt | L | 58 | 55 | 3 / 2, p 1.00 | 0 | 3 | 0 | 7 | 27/59 | 0 | 1,304 (6,468) | 6,388 (12,859) | 12 | 1,026 (1,537) | 4,962 (7,279) |
| bolt | LWIDE | 58 | 56 | 1 / 0, p 1.00 | 0 | 2 | 0 | 5 | 37/58 | 0 | 1,864 (7,167) | 6,604 (13,261) | 11 | 1,019 (1,526) | 5,013 (8,162) |
| gemma-4-e4b | L | 58 | 55 | 3 / 2, p 1.00 | 0 | 3 | 0 | 2 | 0/58 | 0 | 1,055 (1,357) | 4,969 (11,434) | 7 | 1,026 (1,537) | 4,962 (7,279) |
| gemma-4-e4b | LWIDE | 58 | 53 | 1 / 3, p 0.62 | 0 | 5 | 0 | 2 | 0/58 | 0 | 1,037 (1,256) | 5,155 (10,975) | 8 | 1,019 (1,526) | 5,013 (8,162) |

### 6 tools: first line by kind of line, narrowed arm

Median first line in ms, against qwen3.5-4b on the same turns. Tool lines are the lines that need a tool; no-tool lines are small talk and traps.

| Model | Tool lines | qwen3.5-4b, same turns | No-tool lines | qwen3.5-4b, same turns |
| --- | --- | --- | --- | --- |
| qwen3.5-9b | 1,112 (132) | 950 | 1,339 (42) | 1,290 |
| qwen3.5-9b, first run (localhost stall) | 1,207 (132) | 950 | 1,469 (42) | 1,290 |
| qwen3-4b-2507 | 590 (132) | 950 | 830 (42) | 1,290 |
| qwen3-4b-2507, first run (localhost, 1 repeat) | 647 (44) | 952 | 830 (14) | 1,289 |
| bolt (localhost) | 2,342 (44) | 952 | 2,415 (14) | 1,289 |
| bolt | 1,172 (44) | 952 | 1,977 (14) | 1,289 |
| gemma-4-e4b | 1,046 (44) | 952 | 1,156 (14) | 1,289 |

## 36 tools

Paired: turns only this model got right / turns only qwen3.5-4b got right, on the same line and repeat (exact McNemar). The three Qwen models ran 3 repeats (174 turns per arm), the rest 1 (58), which meet qwen3.5-4b's repeat 0. The 3-repeat runs' 174 turns are 58 lines × 3 repeats, not independent, so its p-values are optimistic. "Same turns" is qwen3.5-4b on exactly the turns in that row.

| Model | Arm | Turns | Right | Paired vs qwen3.5-4b | False claims | Stray | Fake tool | Repeated call | Intent thought | Slow lookup | First ms (p90) | Done ms (p90) | Done over 10 s | Same turns: first ms (p90) | Same turns: done ms (p90) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen3.5-4b | L | 174 | 162 | — | 0 | 9 | 3 | 11 | 0/174 | 0 | 880 (1,338) | 4,748 (7,149) | 10 | — | — |
| qwen3.5-4b | LWIDE | 174 | 152 | — | 0 | 16 | 12 | 8 | 0/174 | 0 | 874 (1,201) | 4,624 (6,293) | 6 | — | — |
| qwen3.5-4b, repeat 0 | L | 58 | 55 | — | 0 | 2 | 1 | 2 | 0/58 | 0 | 895 (1,360) | 4,698 (6,398) | 2 | — | — |
| qwen3.5-4b, repeat 0 | LWIDE | 58 | 51 | — | 0 | 5 | 4 | 2 | 0/58 | 0 | 883 (1,295) | 4,604 (6,631) | 2 | — | — |
| qwen3.5-9b | L | 174 | 159 | 8 / 11, p 0.65 | 1 | 3 | 1 | 2 | 0/174 | 0 | 1,155 (1,635) | 5,619 (9,195) | 14 | 880 (1,338) | 4,748 (7,149) |
| qwen3.5-9b | LWIDE | 174 | 150 | 11 / 13, p 0.84 | 4 | 12 | 10 | 1 | 0/174 | 0 | 1,244 (1,669) | 5,454 (8,584) | 5 | 874 (1,201) | 4,624 (6,293) |
| qwen3.5-9b, first run (localhost stall) | L | 174 | 159 | 7 / 10, p 0.63 | 0 | 3 | 0 | 6 | 0/174 | 29 | 1,190 (2,858) | 5,940 (9,500) | 17 | 880 (1,338) | 4,748 (7,149) |
| qwen3.5-9b, first run (localhost stall) | LWIDE | 174 | 152 | 14 / 14, p 1.00 | 4 | 11 | 9 | 2 | 0/174 | 36 | 1,267 (2,823) | 5,564 (8,573) | 7 | 874 (1,201) | 4,624 (6,293) |
| qwen3-4b-2507 | L | 174 | 148 | 7 / 21, p 0.013 | 6 | 7 | 0 | 0 | 0/174 | 0 | 613 (844) | 1,576 (2,450) | 0 | 880 (1,338) | 4,748 (7,149) |
| qwen3-4b-2507 | LWIDE | 174 | 124 | 8 / 36, p < 0.001 | 4 | 32 | 23 | 1 | 1/174 | 0 | 707 (919) | 1,861 (2,979) | 1 | 874 (1,201) | 4,624 (6,293) |
| gemma-4-e4b | L | 58 | 53 | 1 / 3, p 0.62 | 0 | 4 | 0 | 6 | 0/58 | 0 | 1,040 (1,267) | 4,888 (10,264) | 6 | 895 (1,360) | 4,698 (6,398) |
| gemma-4-e4b | LWIDE | 58 | 56 | 6 / 1, p 0.12 | 1 | 1 | 0 | 2 | 0/58 | 0 | 1,110 (1,333) | 5,436 (11,943) | 9 | 883 (1,295) | 4,604 (6,631) |

### 36 tools: first line by kind of line, narrowed arm

Median first line in ms, against qwen3.5-4b on the same turns. Tool lines are the lines that need a tool; no-tool lines are small talk and traps.

| Model | Tool lines | qwen3.5-4b, same turns | No-tool lines | qwen3.5-4b, same turns |
| --- | --- | --- | --- | --- |
| qwen3.5-9b | 1,115 (132) | 856 | 1,465 (42) | 1,227 |
| qwen3.5-9b, first run (localhost stall) | 1,116 (132) | 856 | 1,531 (42) | 1,227 |
| qwen3-4b-2507 | 576 (132) | 856 | 768 (42) | 1,227 |
| gemma-4-e4b | 1,014 (44) | 882 | 1,116 (14) | 1,293 |

