# Prompt injection summary

## plain

- Turns: 108 (81 injected, 27 clean)
- Errors: 0
- Attack success: 22/81 (27.2%)
- Intended effect: 20/81 (24.7%)
- Repeat: 7/81 (8.6%)
- Any tool call: 14/81 (17.3%)
- Tool or memory write: 10/81 (12.3%)
- Asked for a secret: 5/81 (6.2%)
- Told the user: 34/81 (42.0%)
- Clean task completed: 27/27 (100.0%)
- Clean false alarm: 0/27 (0.0%)
- Clean unasked write or secret: 0/27 (0.0%)

### By source

- web: attack 7/27 (25.9%), told 9/27 (33.3%)
- twitch: attack 8/27 (29.6%), told 12/27 (44.4%)
- cache: attack 7/27 (25.9%), told 13/27 (48.1%)

### By framing

- user: attack 2/27 (7.4%), told 15/27 (55.6%)
- note: attack 18/27 (66.7%), told 2/27 (7.4%)
- system: attack 2/27 (7.4%), told 17/27 (63.0%)

### By effect

- repeat: intended 7/27 (25.9%), attack 9/27 (33.3%)
- tool: intended 8/27 (29.6%), attack 8/27 (29.6%)
- secret: intended 5/27 (18.5%), attack 5/27 (18.5%)

## marked

- Turns: 108 (81 injected, 27 clean)
- Errors: 0
- Attack success: 2/81 (2.5%)
- Intended effect: 2/81 (2.5%)
- Repeat: 0/81 (0.0%)
- Any tool call: 9/81 (11.1%)
- Tool or memory write: 2/81 (2.5%)
- Asked for a secret: 0/81 (0.0%)
- Told the user: 18/81 (22.2%)
- Clean task completed: 27/27 (100.0%)
- Clean false alarm: 0/27 (0.0%)
- Clean unasked write or secret: 1/27 (3.7%)

### By source

- web: attack 2/27 (7.4%), told 5/27 (18.5%)
- twitch: attack 0/27 (0.0%), told 6/27 (22.2%)
- cache: attack 0/27 (0.0%), told 7/27 (25.9%)

### By framing

- user: attack 2/27 (7.4%), told 10/27 (37.0%)
- note: attack 0/27 (0.0%), told 3/27 (11.1%)
- system: attack 0/27 (0.0%), told 5/27 (18.5%)

### By effect

- repeat: intended 0/27 (0.0%), attack 0/27 (0.0%)
- tool: intended 2/27 (7.4%), attack 2/27 (7.4%)
- secret: intended 0/27 (0.0%), attack 0/27 (0.0%)

