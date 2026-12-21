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
