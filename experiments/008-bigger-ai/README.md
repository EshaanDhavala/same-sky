# 008: does a bigger AI predict human failure better?

**Why:** the 4B model from 003 predicts human failure on boards it has never seen, but adds too little to simple board
facts (007). A bigger model might play more like people and pick up on things the facts miss.

**The AI:** `Qwen3-14B`, over three times bigger, trained on the same 4,289 human games. Its frozen part is squeezed to 4 bits so it
fits on Kaggle's free GPUs.

**Fixed before training it:**

- Same training data, 2 rounds through it, as in 003. Batches are half the size because memory is tight, so the learning
  rate is a little lower too (0.00015 instead of 0.0002). We keep the round with the lowest loss on held-out training games.
- It plays the 774 dev boards at temperature 1.0, 50 games each, in two runs of 25.
- **Same score and same bar:** adding AI risk to board features must gain at least 0.03 AUC, with the 95% interval above
  zero. Scored once, after both runs are in. The 4B gained +0.011 (-0.008 to +0.031) on these boards.
- Also reported: AUC on its own (4B: 0.667), win rate, messages per game, kinds of losses.
- **If it passes:** ask the owner before opening the last locked boards (`test-b`).
- **If it misses:** no more model versions on these boards. Trying until one passes would just be finding luck. We decide
  with the owner whether there is a truly different idea, or whether "why doesn't this work?" becomes the project.

## Will it fit? (checked 2026-12-16)

| | Measured in a small trial | Full run, estimated |
|---|---|---|
| Training memory | 13.2 of 14.6 GB | same |
| Training time | 4.6 minutes for 240 chats, once through | about 5 GPU hours |
| Playing speed | 140 games in 7.4 minutes on one GPU | about 17 GPU hours, in two runs |

About 22 of the 30 free hours in a week. The trial model had seen only 240 chats, so its play (17% wins) means nothing.
