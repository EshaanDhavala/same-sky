# 003: does an AI trained on human games fail like humans?

**Question:** if a small model learns from real human games, lost ones included, do its failures predict human failures?

`Qwen3-4B`, fine-tuned on 4,289 human games from the train boards. Two copies of it play all 774 dev
boards, 10 times each. It never saw these boards or their outcomes.

**How it is scored**, decided before the games finished:

- A board's risk is the share of its finished AI games that failed.
- **Main number:** gain in AUC when AI risk is added to the board-features model (0.667 on these boards), with a
  95% bootstrap interval. The plan's bar is a gain of at least 0.03 with the interval above zero.
- Also reported: AUC of AI risk alone, win rate (people win 78% here), messages per game, and what kind of
  losses each side has.

The locked test boards stay closed.

Run: `python cloud/launch.py pull tuned-v2 -2`, then `python run.py tuned-v2`.

## First attempt: thrown out because of a bug

`tuned-v1` was built on `Qwen3-4B-Base`. That model's end-of-message marker is an unused blank, identical to about
5,600 other tokens, so it never learned to stop and filled its chats with random text. It won 21% of 1,013 games
and its risk scored 0.498. That measures the bug, not the idea. The scoring rules above did not change.

It was caught by reading the chats, after about 11 GPU hours. Cloud jobs now play a small test batch first and
quit if it looks broken.

## Result: a miss by our own bar, with a real but small signal

| | Untrained (002) | Trained on human games |
|---|---|---|
| AI win rate (people: 78%) | 31-53% | 50% |
| Messages per game | 3.1-3.2 | 4.2 |
| AI risk alone (AUC) | 0.557-0.581 on 240 boards | **0.631** on 774 boards |
| Gain over board features | none | **+0.003** (95% -0.011 to +0.018) |
| Does it add any signal? (p-value) | 0.65-1.00 | 0.036 |

- We needed a gain of 0.03 with the interval above zero. This is not that.
- The AI was never told which boards are hard, yet people failed 31% of the boards it found riskiest and 14% of
  the ones it found safest.
- It loses far more often than people do, and more of its losses are "both picked a shared dot, but different ones".

## Why we are running it again with more games

`noise.py`, looked at **after** the result above: with 10 games a board, AI risk is only about 58% reliable, and
its AUC climbs with more games (1 game 0.552, 2 games 0.577, 5 games 0.608, 10 games 0.631).

So the same model plays 50 fresh games a board, tag `tuned-v2-50`. Fixed before running: same model, boards,
scoring and bar, and it is scored once at 50 games. Because we chose this after seeing a result on the same
boards, a pass here would be a reason to try the locked test, not proof.

## Result with 50 games a board: still a miss, with a clearer signal

All 38,700 games finished, 50 on each of the 774 boards. Scored once, under the rules above.

| | 10 games a board | 50 games a board |
|---|---|---|
| AI win rate (people: 78%) | 50% | 49% |
| AI risk alone (AUC) | 0.631 | **0.667** |
| Board features alone (AUC) | 0.667 | 0.667 |
| Gain from adding AI to features | +0.003 (95% -0.011 to +0.018) | **+0.011** (95% -0.008 to +0.031) |
| Does it add any signal? (p-value) | 0.036 | 0.0024 |

- **The bar is missed on both counts.** We needed a gain of 0.03 with the interval above zero. We got 0.011, and the
  interval includes zero.
- **There is a signal, and it is unlikely to be luck (p = 0.0024).** It is just small once board features are known. That
  p-value is a little generous, because we ran more games after already seeing a hint on these same boards.
- Simply watching the AI play predicts human failure as well as our best board-features model, which learned directly
  from 4,514 boards with known outcomes. Nobody told the AI which boards are hard. But it learned from human games on
  the same 4,289 train boards, so it is not a "no data needed" method.
- The gap that remains: when both miss, the AI more often picks a different shared dot (38% of its losses, people 26%),
  and people more often pick a dot their partner does not have (59%, AI 48%).
- These are the dev boards, seen many times. The locked test boards stay closed.
