# Plan

**Question:** can pairs of AI players predict which co-op puzzles human pairs will fail, on puzzles
nobody has tested yet?

**Final product:** a website where you can play Same Sky with a friend, watch AI pairs play, and see
predicted versus real human failure for each puzzle. Plus the code, the trained model and a write-up.

## The game
Two astronomers look at overlapping patches of the same sky through telescopes that point in slightly
different directions. Some stars are visible to both. They chat, then each picks a star. Same star, they win.

## How we test it
Split OneCommon by board: 4,500 train, 760 dev, 1,500 locked test.
Each AI setup plays every evaluated board 5 times. Its failure rate is its prediction.

| Contender | What it is |
|---|---|
| Board features | Number of shared dots, how distinct they are. AUC 0.667 on dev. |
| Just ask | A strong model looks at the board and guesses whether people will fail |
| Plain AI pairs | Two AIs play normally |
| Told to act human | Same, with a prompt asking for human-like play |
| Handicapped | Blurry perception, short memory, less double-checking |
| Trained | Small open model fine-tuned on human games, failures included |

- **Main score:** AUC for human failure on locked test boards.
- **Win condition:** AI plus board features beats board features alone by at least 0.03 AUC, with a 95%
  interval above zero. The same test is reported for AI alone.
- **Also reported:** calibration, overall failure rate, messages per game, and what kind of mistake was made.

## Phases

### 1. Playable core
Game engine, AI-vs-AI loop, scorer, spending cap, and a visual replay viewer showing both skies and the chat.
- **Done when:** 100 games replay correctly and scoring has tests.
- **Gate:** at least one affordable model wins 40-95% of games. Too low or too high and its failures
  carry no information. If none does, fix the prompt and board description before anything else.

### 2. Do AI failures predict human failures?
Run the first four contenders on dev.
- **Gate:** some AI setup adds signal beyond board features. If none does, go on to phase 3 once. If that
  also fails, the project becomes "why AI playtesters miss what confuses people", using the same tools.

### 3. Make it fail like a person
Tune the handicaps, then fine-tune the small model. Run PhotoBook's highlight trap as a side test.
Choose the final setup on dev, then open the locked test **once**. (Changed 2026-12-15: it is split in two
halves, one for the current AI and one kept for a bigger one. Each is opened once.)
- **Done when:** the locked result is written up, whatever it says. The project is resume-ready here.

### 4. Same Sky, with real people
Build the two-player web version. Choose 20 new boards: 10 predicted easy, 10 predicted hard. Commit the
predictions, then have about 25 pairs play 8 boards each (roughly 200 plays).
- **Win condition:** people fail the predicted-hard boards clearly more often.
- Ages 18+, anonymous, with a consent notice. Ask UCLA's IRB office before treating this as publishable research.

### 5. Stretch
AI designs boards to hit a target difficulty. A "bring your own puzzle" playtest report. A workshop paper.

## Budget
Hard cap $50. A text-only game should cost roughly a tenth of a cent on Claude Haiku (estimate, measure in
phase 1; confirm prices on Anthropic's page first). Fine-tuning uses Kaggle's free GPUs.
$0 version: open models only, on Kaggle, with fewer runs.

## Main risks
| Risk | What we do |
|---|---|
| AI fails for reasons people don't | That is what phase 2 measures, before we spend much |
| Human failure is partly luck | Use 1,500 test boards, report intervals, compare with the baseline |
| Models have seen the public data | Phase 4 uses new boards |
| Data has no license | Keep it out of the repo. Email the authors before releasing the trained model |
| Not enough players | Phases 1-3 need none |
| Scope creep | No 3D, voice, accounts or second game before phase 4 is finished |
