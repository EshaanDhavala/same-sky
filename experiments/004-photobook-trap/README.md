# 004: does AI fall into the same trap people do?

**The trap:** in PhotoBook, two people each see 6 photos and decide, for 3 marked ones, whether their partner has the
same photo. When a shared photo is marked for both, people get it wrong 2% of the time. When it is marked for only one
of them, 38%. The other person has the photo, but says "no" or never mentions it.

**Question:** do AI pairs make that same mistake?

Two copies of untrained `Qwen3.5-4B` play the 300 different rounds people played. Photos are described in words, using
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

- First try: the AI said "yes, I have that one" to almost everything, and was wrong on 68% of photos that were not
  shared (people: 2%). It could play, but not well enough to learn anything from.
- The instructions now ask it to check details before saying yes and to keep messages short. They do not mention that a
  photo can be marked for one player only, because people were not told that either. A test guards this.

Run: `python play.py` for practice on a laptop.
