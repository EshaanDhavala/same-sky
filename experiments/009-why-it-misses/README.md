# 009: why does the AI miss the bar?

The owner chose on 2026-12-21 to make "why doesn't this work?" the project. This experiment looks for the reasons using
data we already have: no new games, no GPU, $0. It reads the dev boards only. The locked boards stay as they are.

**Questions, written before running anything:**

1. **How much room was there?** Each dev board was played by one human pair, so its outcome is one coin flip. Even a
   perfect predictor that knew each board's true failure chance would not score 1.0. How high could it score, and how
   far is that above the board-facts baseline (0.667)?
2. **Could a perfect predictor have passed our bar?** The bar is +0.03 AUC over board facts, with the 95% interval
   above zero, on 774 boards. How often would that be met by luck, by a perfect predictor, and by our AIs?
3. **Where do AI and people fail differently?** Compare how games are lost.
4. **How much did size and more games help?** 4B against 14B, and 1 to 50 games a board.

**Method for 1 and 2.** People's true failure chances cannot be measured from one game a board. The AI's can, because
it played 50 games on every board. So:
- In the "AI world", treat one AI game per board as the outcome and the other 49 as the best possible prediction. This
  measures the ceiling directly, and how much of the room board facts cover.
- For people, assume their true failure chance is the board-facts prediction plus extra board-to-board variation the
  facts miss. Measure the size of that extra variation in the AI world, then simulate people's ceiling at that size and
  across a range around it. This is an estimate under that assumption, not a measurement.

Not a pass/fail test, so there is no bar. Every number comes from `run.py`.

## Result (2026-12-21)

**The short version: the bar was close to the ceiling, and our test could barely see a gain that size.** If people's
failure varies from board to board the way the AI's does, a perfect predictor would only add about +0.047 AUC over
board facts. Our best AI got +0.022, about half of that room, and a real gain that size would pass our test only about
1 time in 4.

**1. How much room was there?**

| | 4B | 14B |
|---|---|---|
| AI world: predicting one AI game from the other 49 (the ceiling) | 0.659 | 0.674 |
| AI world: board facts fit to the AI's own games | 0.631 | 0.627 |
| Share of the room board facts already cover | 82% | 73% |
| Extra board-to-board variation the facts miss (log-odds) | 0.50 | 0.55 |

Even knowing the AI's exact chance of losing on each board, one game is still a coin flip, so the ceiling is only
0.66-0.67. Board facts already get three quarters of the way there.

For people (simulated, assuming their extra variation is like the AI's):

| Extra variation | 0 | 0.5 | 0.55 | 1.0 | 1.5 |
|---|---|---|---|---|---|
| Best possible AUC | 0.665 | 0.710 | 0.712 | 0.786 | 0.840 |
| Room above board facts | 0 | +0.043 | +0.047 | +0.113 | +0.175 |
| A perfect predictor passes the bar | 0% | 77% | 86% | 100% | 100% |

At the AI's level of variation (0.5-0.55), people's ceiling is about 0.71 and the room is about +0.045. If people are
more unpredictable than the AI, there is more room, and the AI is leaving more on the table. We cannot tell which from one
game a board. That is the main limit of this estimate. Rerunning with two other random seeds gave extra variation of
0.47-0.56, a ceiling of 0.707-0.717, and a perfect predictor passing 68-93% of the time.

**2. Could the test have seen it?** With 774 boards, our 95% interval on a gain is about ±0.026 wide. A real gain of:

| Real gain | +0.011 (4B) | +0.022 (14B) | +0.030 | +0.040 | +0.050 |
|---|---|---|---|---|---|
| Chance to pass the bar | 7% | 27% | 50% | 78% | 94% |

So a real gain of exactly +0.03, our bar, passes only half the time.

**3. AI and people lose differently.** Bigger did not change it.

| Lost games where... | People | 4B | 14B |
|---|---|---|---|
| both picked shared stars, but different ones | 26% | 38% | 39% |
| one picked a star the other could not see | 59% | 48% | 48% |
| neither pick was shared | 15% | 14% | 14% |

People more often get confused about which stars are shared. The AI more often finds the shared part, then picks a
different star in it. Training on human chats did not remove this.

**4. Size and games help a little, then flatten.** AI alone, on people:

| Games a board | 1 | 5 | 10 | 25 | 50 |
|---|---|---|---|---|---|
| 4B | 0.552 | 0.601 | 0.629 | 0.656 | 0.667 |
| 14B | 0.557 | 0.620 | 0.645 | 0.673 | 0.683 |

The 14B is ahead at every count by about 0.015. Going from 25 to 50 games added about 0.01.

**What it means.** The AI does track human difficulty. It misses for three reasons that stack: one game a board leaves
little room above simple facts, 774 boards cannot reliably show a gain that small, and the AI fails in a different way
from people. The bar of +0.03 was set before we knew the first two.

Rerun: `python experiments/009-why-it-misses/run.py` (needs `data/runs/tuned-v2-50` and `big-50`; about 20 seconds).
