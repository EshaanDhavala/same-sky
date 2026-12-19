# Status

Last updated 2026-12-19, 4:30pm. Update this file at the end of every work session.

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
- **Public site:** https://eshaandhavala.github.io/same-sky/ with a playable puzzle, a two-player mode, the result and 400
  skies. Its games are the Kaggle run `show`: 20,000 games by `tuned-v2` on our own boards, seeds 3000-3399.
  Rebuild with `python web/build_data.py show 3000`. Pushing a change in `web/` to main updates the site.

## Running now
Step 5 of 008: games run `big-50b` on Kaggle (kernel `same-sky-games-2`), started 4:25pm Central on 2026-12-19, about 8 hours.
Done so far: training (held-out loss 1.815, 4B: 1.861) and `big-50a` (19,350 games, all finished, 49% won, 4.45
messages a game), pulled to `data/runs/big-50a/`. 16.4 GPU hours were left at the start of `big-50b`.
The weekly GPU hours reset 2026-12-26.

## Next: experiment 008, a bigger AI (the owner approved this plan on 2026-12-15)
Rules are fixed in `experiments/008-bigger-ai/README.md`. Small trials showed it trains and plays on Kaggle. Needs about
22 of the 30 weekly hours, so do nothing else big that week. Job files are in `data/jobs/` on the owner's laptop.

1. `.venv/bin/python cloud/launch.py train data/jobs/big-v1.json`. About 5 hours. Slot `-big`, so `tuned-v2` is not overwritten.
2. `.venv/bin/python cloud/launch.py pull-train big-v1 -big`. Check that the held-out loss beats the 4B's 1.861.
3. `.venv/bin/python cloud/launch.py push data/jobs/big-50a.json`. About 9 hours. It plays 20 boards first and stops if they look broken.
4. `.venv/bin/python cloud/launch.py pull big-50a -2` and read some chats. Pull before step 5, which overwrites it.
5. The same with `big-50b`, then `.venv/bin/python experiments/008-bigger-ai/run.py`. Score once, write it up.

- If it passes: ask the owner before opening `test-b`, the last locked boards (734).
- If it misses: stop making new model versions. Sit down with the owner: is there a truly different idea, or does the
  project become "why doesn't this work"? 006 is a start on that.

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
