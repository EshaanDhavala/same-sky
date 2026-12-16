# 005: would a steadier AI fail more like people?

**Why:** in experiment 003 the AI trained on human games lost 51% of its games. People lose 22%. It picks its words and
its dot at full randomness ("temperature" 1.0), so some losses may be random slips that say nothing about the board.

**Question:** if we turn the randomness down until it wins about as often as people, do its losses line up better with
human losses?

**Fixed before any of these games were played:**

1. **Choose the temperature without looking at human results.** The model plays 200 boards we generated ourselves, twice
   each, at temperatures 0.7, 0.5, 0.3 and 0.1. We keep the one whose win rate is closest to 78%, the human rate.
2. **Then one real run:** the same model at that temperature plays the same 774 dev boards, 50 games each.
3. **Same score and same bar as 003:** adding AI risk to board features must gain at least 0.03 AUC, with the 95%
   interval above zero. Scored once. For comparison, temperature 1.0 gained +0.011 (-0.008 to +0.031).

This is another try on dev boards we have used before, so a pass would be a reason to ask about the locked test, not proof.

## Step 1: temperature 0.3 chosen

| Temperature | 0.7 | 0.5 | 0.3 | 0.1 |
|---|---|---|---|---|
| Win rate on 200 generated boards, 2 games each | 58% | 62% | **69%** | 68% |

None reaches the human 78%, and 0.3 and 0.1 are too close to tell apart. The rule picks 0.3.
Numbers: `python pick_temperature.py`. Job for step 2: tag `steady-50`, then `python run.py steady-50`.
