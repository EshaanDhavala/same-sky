# Status

Last updated 2026-12-16, just after midnight. Update this file at the end of every work session.

## Where we are
Phase 3 of `PLAN.md`: make the AI fail like a person. The bar: adding AI risk to board features gains at least 0.03
AUC, with the 95% interval above zero.

- **002, untrained AI:** no signal. Done.
- **003, AI trained on human games (`tuned-v2`), 50 games a board:** a miss. Gain +0.011 (-0.008 to +0.031). On its own
  the AI scores 0.667, the same as our best board-features model. Done.
- **004, PhotoBook trap:** cannot tell. Free models say yes too easily to play it properly. Done.
- **005, the same AI playing more steadily (temperature 0.3):** a miss. Gain +0.012 (-0.006 to +0.030). Done.
- **006, a look at why:** the AI finds boards hard for the same reasons people do, but mostly knows what the simple
  board facts already say. More games will not help. Done.
- **007, locked test, first half (737 boards):** misses the main bar, gain +0.020 (-0.004 to +0.044). But the AI alone does
  predict human failure: 0.695 (0.651 to 0.736). Done. The other half, `test-b`, is still locked.

## Running now
Nothing.

## Next (the owner's plan)
1. After the GPU reset on 2026-12-19 (UTC), train a bigger AI on the same human games and tune it on dev only. Small
   trial first. It has to fit in free GPU hours.
2. If it clears the bar on dev, ask the owner before opening `test-b`.
3. If it misses, sit down with the owner: is there another way to make this work, or does the project become "why AI
   playtesters miss what confuses people"? 006 is a start on that.

## Ask the owner before
Spending money or using a new API key, opening the locked test boards, contacting anyone, publishing the trained
model or anyone else's data, or changing what the project is about. Everything else: keep going.

## Lessons that cost us time
- Run a small trial and read the chats before any big run. A broken model once used 11 GPU hours.
- Kaggle gives 30 free GPU hours a week, resetting 2026-12-19 (UTC). Check with `.venv/bin/kaggle quota`. 2.8 were
  left just after midnight on 2026-12-16, with nothing running.
- Kaggle blocks us for a few minutes if we ask it things too often. Check every 4 minutes at most.
- The laptop is slow: about a minute per PhotoBook round. Use a short Kaggle trial instead (about 0.3 hours).
- Laptop tests are free: `web/make_games.py` plays the trained model on this machine.
- Trained models live in `data/models/` (not committed). The one to use is `data/models/tuned-v2/merged`.
