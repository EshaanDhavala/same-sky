# Same Sky

Can AI players predict where people get stuck in a co-op puzzle?

We trained a small AI on real human games, then had two copies of it play 737 boards it had never seen, 50 times each.
Its failures do predict human ones: people failed 10% of the fifth of boards the AI found safest, and 49% of the fifth
it found riskiest (AUC 0.695, where 0.5 is guessing). But simple facts about a board, like how many dots both
players share, predict almost as well (0.682), and adding the AI to them did not help enough to pass the bar we set
beforehand. [Full result](experiments/007-locked-test-a/README.md).

Next: a bigger AI. If it does better on the practice boards, it gets its own test on a second set that is still locked. See [the plan](docs/PLAN.md) and
[what we know so far](docs/FINDINGS.md).
