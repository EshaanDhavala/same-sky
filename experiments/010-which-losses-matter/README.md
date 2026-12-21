# 010: which of the AI's losses line up with people's?

009 found that the AI loses differently from people. People mostly lose because one of them picked a star the other could
not see. The AI more often finds the shared stars, then the two pick different ones.

**Question, written before running anything:** on the dev boards, does the AI's risk predict human failure better if we
count only one kind of AI loss? We compare three risk scores per board, each from the same 50 games:
- all losses (what 003 and 008 used),
- only losses where a pick was a star the other player could not see ("confused about what is shared"),
- only losses where both picks were shared stars, but different ones ("agreed on the area, not the star").

For each: AUC on its own, and the gain over board facts, scored the same way as 008, for both the 4B and the 14B.

**This is a look, not a test.** It uses the same dev boards we already know the answers for, so any score that looks
better here is only an idea. It could only be confirmed on boards nobody has opened (`test-b`), which needs the
owner's OK. No new games, no GPU, $0.

## Result (2026-12-21)

| | 4B alone | 4B gain | 14B alone | 14B gain |
|---|---|---|---|---|
| All losses (share of games: 51%) | 0.667 | +0.011 | 0.683 | +0.022 |
| Confused about what is shared (31%) | 0.674 | +0.009 | 0.681 | +0.016 |
| Same area, other star (20%) | **0.435** | -0.005 | **0.435** | -0.005 |

- **The AI's own kind of loss points the wrong way.** Boards where AI pairs often pick different shared stars are boards
  people find *easier* than average (AUC below 0.5). These are mostly boards with many shared stars, where people
  rarely fail but the AI has more stars to mix up.
- **Dropping those losses does not help.** Counting only the people-like losses scores about the same alone and gains a
  little less. Board facts already know how many stars are shared, so the combined model was already discounting the
  AI's own kind of loss.
- So the different way of losing is real, but it is not what holds the gain down. The main limits are the ones in 009:
  little room above board facts and a test too small to see the gain.

Rerun: `python experiments/010-which-losses-matter/run.py` (needs `data/runs/tuned-v2-50` and `big-50`).
