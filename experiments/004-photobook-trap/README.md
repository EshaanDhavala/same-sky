# 004: does AI fall into the same trap people do?

**The trap:** in PhotoBook, two people each see 6 photos and decide, for 3 marked ones, whether their partner has the
same photo. When a shared photo is marked for both, people get it wrong 2% of the time. When it is marked for only one
of them, 38%. The other person has the photo, but says "no" or never mentions it.

**Question:** do AI pairs make that same mistake?

Two copies of untrained `Qwen3-14B` (a compressed version that fits Kaggle's GPUs) play the 300 different rounds people played. Photos are described in words, using
three captions people wrote for each one (COCO). 20 rounds are for practice. The other 280 are the real test.

**How it is scored**, decided before the real rounds were played:

- **Main number:** how often the AI is wrong on shared photos marked for one player, minus how often it is wrong on
  shared photos marked for both. The 95% interval redraws whole rounds. People's gap on the same rounds is shown next to it.
- **Same trap** means a gap of at least 0.10 with the interval above zero.
- **It only counts if the AI can play:** at most 25% wrong on photos marked for both, and at most 25% wrong on photos
  that are not shared. Otherwise the result is "cannot tell", whatever the gap.
- Also reported: whether the AI struggles with the same trap photos people do. Expect little: people themselves only
  partly agree on which ones are hard.

**Limits:** both players read the same captions, so describing a photo is easier than for people. Each round is played
alone, while people played five in a row. This model has never seen human games of PhotoBook.

## Practice rounds

Each try used the same 20 practice rounds. Wrong answers in finished rounds, where people are
at 2% for both kinds:

| Try | Model | Marked for both | Not shared | What the chats showed |
|---|---|---|---|---|
| 1 | Qwen3.5 4B | 9% | 68% | Says "yes, I have that one" to almost everything |
| 2 | Qwen3.5 4B, told to check details | 22% | 31% | Ignores answers its partner just gave (stopped after 16 rounds) |
| 3 | Qwen3 14B, one final question per photo | 3% | 31% | Describes photos without asking, and the partner echoes them back |
| 4 | Same, told to ask questions and answer yes or no first | 1% | **46%** | Clear questions and answers, but far too many wrong "yes" answers |

In try 3, 10 of 60 rounds broke off because a player kept quoting photo numbers. Digits are now blocked in messages.

**Try 4 is the last one**, decided before running it. If it is wrong on more than 25% of either kind, the real rounds are
not played and the answer is "cannot tell with the free models we have".

The instructions never mention that a photo can be marked for one player only, because people were not told that either.
A test guards this.

Run: `python cloud/launch.py pull photobook-trial2`, then `python run.py photobook-trial2`. Real rounds: tag `photobook`.

## Result: cannot tell

Try 4 missed the limit, so the 280 real rounds were **not played**. We do not know whether AI falls into the human trap.

What the practice rounds do suggest, from 20 rounds only: these models make the opposite mistake. They say yes too
easily. With people the trap works by saying no, or nothing, about a photo they do have. Part of the AI's problem
is vague questions: "a man sitting on a bike" can honestly fit two different photos.

Worth another try only with a stronger model, which would cost money, so that is the owner's call.
