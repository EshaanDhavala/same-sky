# 007: the locked test, first half

**Question:** does what we saw on the dev boards hold on boards we never tuned on?

The owner approved opening the locked boards on 2026-12-15. A bigger AI may be tried later, so the locked boards were
split in two at random (by board id) before opening any. This experiment opens half A. **Half B stays locked** for that later model.

**Fixed before opening half A:**

- **The AI:** the one from experiment 003. `tuned-v2`, temperature 1.0, 50 games on every board. It was chosen over the
  steadier one (005) because it scored higher on its own (0.667 against 0.644).
- **Main question, same bar as always:** does adding AI risk to board features gain at least 0.03 AUC, with the 95%
  interval above zero? On dev it gained 0.011, so we expect a miss.
- **Second question:** does the AI alone predict human failure? Yes if the 95% interval of its AUC is entirely above 0.5.
- The baseline is the same board-features model, fitted on train boards only.
- If the time limit cuts the run short, boards are scored on whatever games they have, and we say so.
- Scored once. `run.py` refuses to run a second time. The result is written up whatever it says.

**Not perfectly untouched:** the first planning check (`checks/onecommon_check.py`) looked at all the boards and their human
results, before any split, to see whether simple facts predict failure at all. The AI was never trained or tuned on these boards.

## Result: misses the main bar, but the AI alone does predict human failure

All 36,850 games finished, 50 on each of the 737 boards. Scored once, on 2026-12-16.

| | Dev boards (003) | Locked half A |
|---|---|---|
| Human fail rate | 22% | 25% |
| AI win rate | 49% | 49% |
| Board features alone (AUC) | 0.667 | 0.682 |
| AI risk alone (AUC) | 0.667 | **0.695** (95% 0.651 to 0.736) |
| Gain from adding AI to features | +0.011 (95% -0.008 to +0.031) | **+0.020** (95% -0.004 to +0.044) |
| Does it add any signal? (p-value) | 0.0024 | below 0.0001 |

- **Main question: no.** The gain had to be at least 0.03 with the interval above zero. It is 0.020 and the interval
  includes zero.
- **Second question: yes.** The AI alone predicts human failure on boards it was never tuned on. The whole interval is
  well above 0.5. From the fifth of boards it found safest to the fifth it found riskiest, people failed 10%, 14%, 25%,
  29% and 49%.
- The AI scored a little higher than board features here (0.695 against 0.682). We did not plan a test of that gap, so it
  is not a claim that the AI is better.
- The p-value and the bar answer different questions. The AI very likely adds something. We cannot show it adds enough.

Half B (734 boards) has not been opened.
