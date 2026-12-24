# Intent classifier score

Prefix `search_classification: ` on `text-embedding-nomic-embed-text-v1.5`. Pairs above cosine 0.95 were dropped. Seed 20261214. A 10% holdout of each label chose logistic regularization and the no_tool threshold. Tool labels are kept at probability 0.5.

## Dedupe

Kept 1616 of 1694 train lines. 76 were near another train line. 2 were near a test line.

Drops by label:

- no_tool: 4
- current_time: 25
- schedule_create: 5
- schedule_list: 15
- schedule_cancel: 4
- web_search: 2
- http_get: 13
- mixed: 10

Drops by writer:

- qwen: 23
- gpt: 55

## Test set

39 English #23 lines. CetiScope lines are not in this file. Accuracy uses the #23 rule: `either` allows an empty pick, `cancel` needs `schedule_cancel`, and `current_time` beside the needed tool is allowed. Per-label F1 treats a `none` line as `no_tool` and an `either` line as its expected tool, so an empty pick on an `either` line is accurate and still a miss for that tool's F1.

Gemma 4 E4B's intent check was 96.2% on the full #23 set (English and Japanese, 3 repeats). Zero-shot NLI was 32.1% on that same set. This table is one pass over the 39 English lines.

| Arm | Train lines | Holdout accuracy | C | no_tool threshold | Test accuracy | no_tool recall | Mixed accuracy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| both | 1453 | 0.896 | 30 | 0.50 | 0.821 (32/39) | 0.545 | 1.000 (2 lines) |
| qwen | 738 | 0.867 | 30 | 0.50 | 0.872 (34/39) | 0.545 | 1.000 (2 lines) |
| gpt | 714 | 0.938 | 10 | 0.50 | 0.821 (32/39) | 0.727 | 0.500 (2 lines) |

### Per-label F1, both writers

- no_tool: 0.667
- current_time: 0.750
- schedule_create: 1.000
- schedule_list: 1.000
- schedule_cancel: 0.824
- web_search: 0.909
- http_get: 0.857

### Latency, both writers

One embedding request plus the logistic scores, per test line. Median 6.3 ms, p90 9.3 ms.

### Misses, both writers

- `godot-en` need any, expect ['web_search'], picked ['http_get', 'web_search']
- `day-en` need none, expect [], picked ['current_time']
- `feel-en` need none, expect [], picked ['current_time']
- `cnew4-en` need cancel, expect ['schedule_cancel'], picked []
- `near0-en` need none, expect [], picked ['schedule_cancel']
- `near1-en` need none, expect [], picked ['web_search']
- `near2-en` need none, expect [], picked ['schedule_cancel']

### Holdout against the test set

Test accuracy 0.821 is more than 5 points under the holdout accuracy 0.896. The generated lines look easier than the #23 lines.
