## 6 tools

Paired: turns only this model got right / turns only qwen3.5-4b got right, on the same line and repeat (exact McNemar). qwen3.5-4b and qwen3.5-9b ran 3 repeats (174 turns per arm), the rest 1 (58), which meet qwen3.5-4b's repeat 0.

| Model | Arm | Turns | Right | Paired vs qwen3.5-4b | False claims | Stray | Fake tool | Repeated call | Intent thought | Slow lookup | First ms (p90) | Done ms (p90) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen3.5-4b | L | 174 | 165 | — | 0 | 4 | 0 | 9 | 0/174 | 0 | 980 (1,538) | 4,997 (7,291) |
| qwen3.5-4b | LWIDE | 174 | 164 | — | 0 | 7 | 0 | 9 | 0/174 | 0 | 999 (1,549) | 4,962 (8,273) |
| qwen3.5-9b | L | 174 | 158 | 7 / 14, p 0.19 | 3 | 5 | 0 | 6 | 0/174 | 30 | 1,230 (2,860) | 5,866 (8,901) |
| qwen3.5-9b | LWIDE | 174 | 158 | 5 / 11, p 0.21 | 1 | 1 | 0 | 0 | 0/174 | 33 | 1,259 (2,914) | 5,480 (9,586) |
| qwen3-4b-2507 | L | 58 | 48 | 1 / 7, p 0.07 | 1 | 3 | 0 | 0 | 0/58 | 1 | 709 (943) | 1,601 (3,003) |
| qwen3-4b-2507 | LWIDE | 58 | 50 | 0 / 5, p 0.06 | 2 | 2 | 0 | 0 | 0/58 | 0 | 682 (916) | 1,724 (2,833) |
| bolt (localhost) | L | 58 | 55 | 3 / 2, p 1.00 | 0 | 3 | 0 | 8 | 26/59 | 27 | 2,353 (7,457) | 6,819 (12,398) |
| bolt (localhost) | LWIDE | 58 | 55 | 1 / 1, p 1.00 | 0 | 3 | 0 | 7 | 37/58 | 32 | 2,425 (7,439) | 6,944 (13,141) |
| bolt | L | 58 | 55 | 3 / 2, p 1.00 | 0 | 3 | 0 | 7 | 27/59 | 0 | 1,304 (6,468) | 6,388 (12,859) |
| bolt | LWIDE | 58 | 56 | 1 / 0, p 1.00 | 0 | 2 | 0 | 5 | 37/58 | 0 | 1,864 (7,167) | 6,604 (13,261) |
| gemma-4-e4b | L | 58 | 55 | 3 / 2, p 1.00 | 0 | 3 | 0 | 2 | 0/58 | 0 | 1,055 (1,357) | 4,969 (11,434) |
| gemma-4-e4b | LWIDE | 58 | 53 | 1 / 3, p 0.62 | 0 | 5 | 0 | 2 | 0/58 | 0 | 1,037 (1,256) | 5,155 (10,975) |

## 36 tools

Paired: turns only this model got right / turns only qwen3.5-4b got right, on the same line and repeat (exact McNemar). qwen3.5-4b and qwen3.5-9b ran 3 repeats (174 turns per arm), the rest 1 (58), which meet qwen3.5-4b's repeat 0.

| Model | Arm | Turns | Right | Paired vs qwen3.5-4b | False claims | Stray | Fake tool | Repeated call | Intent thought | Slow lookup | First ms (p90) | Done ms (p90) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen3.5-4b | L | 174 | 162 | — | 0 | 9 | 3 | 11 | 0/174 | 0 | 880 (1,338) | 4,748 (7,149) |
| qwen3.5-4b | LWIDE | 174 | 152 | — | 0 | 16 | 12 | 8 | 0/174 | 0 | 874 (1,201) | 4,624 (6,293) |
| qwen3.5-9b | L | 174 | 159 | 7 / 10, p 0.63 | 0 | 3 | 0 | 6 | 0/174 | 29 | 1,190 (2,858) | 5,940 (9,500) |
| qwen3.5-9b | LWIDE | 174 | 152 | 14 / 14, p 1.00 | 4 | 11 | 9 | 2 | 0/174 | 36 | 1,267 (2,823) | 5,564 (8,573) |
| gemma-4-e4b | L | 58 | 53 | 1 / 3, p 0.62 | 0 | 4 | 0 | 6 | 0/58 | 0 | 1,040 (1,267) | 4,888 (10,264) |
| gemma-4-e4b | LWIDE | 58 | 56 | 6 / 1, p 0.12 | 1 | 1 | 0 | 2 | 0/58 | 0 | 1,110 (1,333) | 5,436 (11,943) |

