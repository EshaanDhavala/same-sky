# 002: do AI failures match human failures?

**Question:** on boards where we know whether people failed, do AI pairs fail the same ones?

Three setups play the same 240 dev boards, 3 times each:

- `plain`: normal play
- `human-prompt`: told to play like a casual person
- `blurry`: each player sees size, shade and position with its own small errors

**How it is scored**, decided before running:

- A board's risk is the share of its finished AI games that failed. Broken-off games are left out and counted separately.
- Main number: gain in AUC when AI risk is added to the board-features model, with a 95% bootstrap interval.
  The features model learns from all 4,514 training boards. How much weight AI risk gets is
  cross-validated on these 240 boards.
- Also reported: AUC of AI risk alone, AI win rate, messages per game.

**What this can and cannot show:** 240 boards hold about 53 human failures, so only a large effect will
show up clearly. This is a screen for choosing what to scale up, not the final answer.

The games run on Kaggle with Qwen3.5 4B: blurry means size off by about 1 step, shade by 18 and position by 7.

Run: `python cloud/launch.py pull 002`, then `python run.py qwen3.5-4B`.

## Result: no

| Setup | AI win rate | AI risk alone (AUC) | Features + AI (AUC) | Gain (95%) |
|---|---|---|---|---|
| plain | 47% | 0.569 | 0.693 | -0.016 (-0.022 to -0.011) |
| human-prompt | 53% | 0.557 | 0.698 | -0.012 (-0.021 to -0.003) |
| blurry | 31% | 0.581 | 0.695 | -0.015 (-0.024 to -0.005) |

Board features alone score 0.710 on these 240 boards. None of the three setups adds anything. Asking the
model to act human raised its win rate but did not make its failures more human.

The gains look reliably negative partly because cross-validation costs a little when a signal is useless. So
`chance_ai_adds_nothing` was added afterwards, before experiment 003 was scored. It is a direct test of
whether AI risk adds any signal.

Known flaw: some chats used "#2" style dot numbers, which slipped past the filter. Fixed for later runs.
