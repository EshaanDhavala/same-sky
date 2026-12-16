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
