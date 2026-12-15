# 003: does an AI trained on human games fail like humans?

**Question:** if a small model learns from real human games, lost ones included, do its failures predict human failures?

`Qwen3-4B-Base`, fine-tuned on 4,289 human games from the train boards. Two copies of it play all 774 dev
boards, 10 times each. It never saw these boards or their outcomes.

**How it is scored**, decided before the games finished:

- A board's risk is the share of its finished AI games that failed.
- **Main number:** gain in AUC when AI risk is added to the board-features model (0.667 on these boards), with a
  95% bootstrap interval. The plan's bar is a gain of at least 0.03 with the interval above zero.
- Also reported: AUC of AI risk alone, win rate (people win 78% here), messages per game, and what kind of
  losses each side has.

The locked test boards stay closed.

Run: `python cloud/launch.py pull tuned-v1 -2`, then `python run.py tuned-v1`.
