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
