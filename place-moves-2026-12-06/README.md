# Place moves: wasted tool rounds

## Question

On gemma-4-e4b, a move line was spending a tool round on `get_room` and then sending the same failed `change_place` or `go_to` again. A second walk in the same turn came back as the one-move refusal.

After CetiMind refuses an identical failed call, drops `go_to`, `come_here`, and `change_place` once a move has counted, and puts the current place and the place ids in the tool prompt, how often does she reach the place, and do those wasted calls stop?

## Setup

- **Harness:** CetiMind `bench/places/bench.py`. It runs `reply_turn` against a fake CetiSpace. The probe records calls that reach a handler. A locally refused repeat is absent from `turns.jsonl`.
- **Arms:** `base` matches the fixture's exact place ids. `names` also accepts a place's display name. `names` is a harness flag, not part of the CetiMind change.
- **Reached:** the fake ends in the case's place, and on its spot when the case names one. `two-walks` names only `room`, so a turn that stops at the window still counts as reached.
- **Model:** `google/gemma-4-e4b` at `http://127.0.0.1:9977/v1`, chat temperature 0.6, chat thinking on, `think_tools` follow, `think_replies` off. Room tools were on (`custom`: timer, web, room).
- **December 6 commit:** `d60128a`. `run-2026-12-06/run.json` has those settings. December 5 did not record a commit. Its `run.json` says so. The model name is the one in that run's folder.

## Results

| Run | Arm | Turns | Reached | First call `get_room` | One-move refusals | Repeated failed calls that ran |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-05 | base | 11 | 5/11 | 10/11 | 4 | 6 turns |
| 2026-12-06 | base | 42 | 26/42 | 6/42 | 0 | 0 |
| 2026-12-06 | names | 42 | 32/42 | 5/42 | 0 | 0 |

December 5 is one trial of the 11 English cases. December 6 is 3 repeats of those 11 plus 3 Japanese cases (`ja-market`, `ja-cafe`, `ja-room`).

On the 11 shared cases, reach is 19/33 on December 6 base and 25/33 on names, against 5/11 on December 5. Median seconds on the shared cases, December 6 base repeat 0, is 7.48 s. December 5's median is 14.92 s. Three repeats is a thin rate, and December 5 is a single trial.

- **The wasted calls stop.** No December 6 turn records two failed calls with the same name and arguments. No turn records the one-move refusal. December 5 had both: 6 turns retried a failed call, and 4 turns hit the one-move line.
- **`get_room` is no longer the opening call on most turns.** December 5 opened with it on 10 of 11. December 6 base opens with it on 6 of 42, names on 5 of 42. The intent check still picks it alone on 9 of 42 in each arm. On several of those the first call is `go_to` anyway, because this endpoint does not force a named tool.
- **`hall` drops on base.** December 5 reached it (a failed `go_to`, then `change_place`). December 6 base is 0/3 and names is 1/3. After `go_to` with place `Hall` and no spot failed as `unknown_spot`, the later run usually stopped instead of falling back to `change_place`. The fake still requires a spot on `go_to`.
- **`cafe-booth` and `hall-then-market` stay at 0.** 0/3 on both arms. `two-walks` stays reached (3/3) and gets slower: 8.11 s on December 5, then a median of 13.40 s on base and 13.97 s on names. The case only requires `room`. After the first walk the later rounds cannot walk to the shelf, so they call `do` or `get_room`.
- **`names` clears `unknown_place`.** 13 such calls on base (10 turns), 0 on names. That arm is the fixture accepting display names.

## Runs

- `run-2026-12-05/`: one base trial. `turns.jsonl` and `run.json`. No `summary.json`.
- `run-2026-12-06/`: 3 repeats of `base` and `names`. `turns.jsonl`, `summary.json`, and `run.json`. `summary.json` matches the turn file for reach counts, place arguments, and per-case rates. Its `median_seconds` is `sorted(seconds)[n // 2]`, the upper of the two middle values (8.16 s base, 5.73 s names). The midpoint of the same lists is 7.98 s and 5.70 s.
