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

## Result: a miss, and about the same as before

All 38,700 games finished, 50 on each board. Scored once, under the rules above.

| | Temperature 1.0 (003) | Temperature 0.3 |
|---|---|---|
| AI win rate (people: 78%) | 49% | **68%** |
| Messages per game | 4.2 | 3.3 |
| AI risk alone (AUC) | 0.667 | 0.644 |
| Gain from adding AI to features | +0.011 (95% -0.008 to +0.031) | **+0.012** (95% -0.006 to +0.030) |
| Does it add any signal? (p-value) | 0.0024 | 0.0039 |

- **The bar is missed:** we needed a gain of 0.03 with the interval above zero.
- Playing more steadily fixed the win rate and the mix of mistakes looks somewhat more human, but it did not make the AI
  better at telling which boards people fail. The random slips were not what was holding it back.
- The p-value is a little generous, because these boards have been used before.
- The locked test boards stay closed.
