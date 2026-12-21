# Findings

## OneCommon is the main dataset (checked 2026-12-14)
Two players each see 7 dots, only some shared, and must agree on one shared dot.
Rerun: `python3 checks/onecommon_check.py`

- 6,760 human games on 6,759 different boards. Humans succeed 76.8% of the time.
- Success by number of shared dots: 4 shared 65.8%, 5 shared 77.0%, 6 shared 87.0%.
- Simple board features first reached AUC 0.657. A stronger non-AI model on more board facts reaches **0.667 on
  the dev boards (95% 0.622-0.710). This is the number to beat.** (Experiment 001.)
- Each board was played about once, so we cannot measure the best possible score.

## PhotoBook tests one human weakness, not difficulty (checked 2026-12-14)
Rerun: `python3 checks/photobook_check.py`

- 2,502 games, but only 300 different rounds, each played by a median of 82 pairs. 95.3% of marks are correct.
- When a shared photo is highlighted for both players, they get it wrong 2.3% of the time.
  When it is highlighted for only one of them, 37.6%.
- Difficulty first looked very consistent across pairs (split-half 0.94). That was mostly the effect above.
  Inside each group it drops to 0.25-0.30, too weak for predicting difficulty puzzle by puzzle.

## Why the AI misses (dev boards, 2026-12-21, experiment 009)
Rerun: `python experiments/009-why-it-misses/run.py`
- **Little room above board facts.** One game a board is a coin flip. In the AI's own games, where we know each board's
  true chance, even a perfect prediction scores only 0.66-0.67, and board facts already cover 73-82% of the room.
- **For people (simulated, assuming they vary like the AI):** the best possible AUC is about 0.71, so the room above board
  facts is about +0.045. Our best AI got +0.022, about half of it.
- **The test was too small for a gain that size.** With 774 boards, a real gain of +0.022 passes our bar 27% of the time,
  and a real +0.03 only 50%.
- **The AI loses differently.** 39% of its losses are both players picking different shared stars (people 26%); 48% are
  one pick the other can't see (people 59%). The 14B is the same as the 4B here.

## Which AI losses line up with people's (dev boards, 2026-12-21, experiment 010, a look)
Rerun: `python experiments/010-which-losses-matter/run.py`
- The AI's own kind of loss (both pick shared stars, but different ones) happens on boards people find easier: AUC 0.435
  for both AIs. Counting only people-like losses does not raise the gain (14B: +0.016 against +0.022 for all losses).

## A bigger AI, Qwen3 14B (dev boards, 2026-12-20, experiment 008)
- **A miss.** Adding it to board features gains +0.022 AUC (95% -0.004 to +0.047). The 4B gained +0.011.
- Alone it scores 0.683 (4B: 0.667). It wins 49% of games, like the 4B. 50 games on each of 774 boards.
- This was the last model version planned for these boards, so `test-b` stays locked.

## Locked test, first half (2026-12-16, experiment 007)
737 boards the AI was never trained or tuned on, 50 AI games each, scored once by rules fixed beforehand.
- **Misses our main bar.** Adding the AI to board features gains +0.020 AUC (95% -0.004 to +0.044). The bar is +0.03 with
  the interval above zero.
- **The AI alone does predict human failure:** AUC 0.695 (95% 0.651 to 0.736). Board features alone score 0.682. People
  failed 10% of the fifth of boards the AI found safest and 49% of the fifth it found riskiest.

## Do AI failures predict human failures? (dev boards, 2026-12-15)
- Untrained Qwen3.5 4B: no. Nothing beyond the board-features baseline (experiment 002).
- Qwen3 4B trained on 4,289 human games, 50 games a board: a small signal (p = 0.0024), but **a miss by our bar**. Adding
  it to the baseline gains +0.011 AUC (95% -0.008 to +0.031). The bar is +0.03 with the interval above zero.
- On its own, that AI's failure rate scores AUC 0.667, the same as the baseline. With only 10 games a board it scored
  0.631, so the number of games matters. (Experiment 003.)
- The same AI with less randomness (experiment 005): it wins 68% of games instead of 49%, much closer to people's 78%, but
  predicts human failure no better. Gain +0.012 (95% -0.006 to +0.030), **a miss again**. Alone it scores 0.644.
- Why it adds so little (experiment 006, a look around, not a test): the AI finds boards hard for the same reasons people
  do, but those are mostly facts the baseline already has. People failed 9% of the fifth of boards the AI found safest
  and 39% of the fifth it found riskiest.
- PhotoBook trap (experiment 004): **cannot tell.** The free models say "yes, I have that photo" too easily. Even the best
  wording left them wrong on 31-46% of photos that were not shared (people: 2%), so the real rounds were never played.

## Local models (checked 2026-12-14)
Rerun: `python3 checks/local_play_smoke.py` (needs Ollama running)

- llama3.2 3B on the M3: about 30 seconds a game, 8 tokens/second, on battery.
- It won 0 of 12 games, with 5 malformed replies. The loop works; that model with that prompt does not.

## Closest existing work found
- arXiv 2509.03805: three AI models play PhotoBook against themselves, compared to humans overall.
  No training, no puzzle-level difficulty, no prediction of human outcomes.
- arXiv 2606.28514 (GPTNT): AI pairs on Keep Talking and Nobody Explodes. Benchmark only.
- arXiv 2410.02829: LLM play tracks human difficulty in Wordle and Slay the Spire. Single player.
- arXiv 2310.17140 and 2109.05042: AI partners on OneCommon. They aim to win, not to fail like people.
