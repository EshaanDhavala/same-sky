# Status

Last updated 2026-12-21, afternoon.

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
- **008, bigger AI (Qwen3 14B):** a miss on dev, gain +0.022 (-0.004 to +0.047). Done.
- **009, why it misses:** little room, a small test, and a different way of losing. Done.
- **010, which losses matter:** the AI's own kind of loss points the wrong way, but dropping it does not help. Done.
- **Public site:** https://eshaandhavala.github.io/same-sky/ with a playable puzzle, a two-player mode, the result and 400
  skies. Its games are the Kaggle run `show`: 20,000 games by `tuned-v2` on our own boards, seeds 3000-3399.
  Rebuild with `python web/build_data.py show 3000`. Pushing a change in `web/` to main updates the site.

## Running now
Nothing. 8.6 free GPU hours left this week; they reset 2026-12-26.

## Next: the project is now "why doesn't this work?" (owner's choice, 2026-12-21)
- **009 done:** little room above board facts (people's ceiling about 0.71 if they vary like the AI), a test too small to
  see a gain that size, and a different way of losing. See `experiments/009-why-it-misses/README.md`.
- **010 done (a look):** the AI's own kind of loss happens on boards people find easy (AUC 0.435), but counting only
  people-like losses does not raise the gain. 009 is on the site as "Why it misses".
- README, site and portfolio now lead with "why it misses". No new model versions on the dev boards.
- Open ideas for the owner: (1) a real-player test on new skies, the only way to measure people's own board-to-board
  variation (needs consent, recruiting, and a way to save games); (2) a short paper-style write-up of 009.
- Optional later, needs the owner: phase 4 with real players on new boards, which also measures people's true variation.

## Ask the owner before
Spending money or using a new API key, opening the locked test boards, contacting anyone, publishing the trained
model or anyone else's data, or changing what the project is about. Everything else: keep going.

## Lessons that cost us time
- Run a small trial and read the chats before any big run. A broken model once used 11 GPU hours.
- Kaggle gives 30 free GPU hours a week, resetting 2026-12-19 (UTC). Check with `.venv/bin/kaggle quota`. 2.2 were
  left at 1am on 2026-12-16, with nothing running.
- Kaggle blocks us for a few minutes if we ask it things too often. Check every 4 minutes at most.
- The laptop is slow: about a minute per PhotoBook round. Use a short Kaggle trial instead (about 0.3 hours).
- Laptop tests are free: `checks/laptop_games.py` plays the trained model on this machine.
- Trained models live in `data/models/` (not committed). The one to use is `data/models/tuned-v2/merged`.
