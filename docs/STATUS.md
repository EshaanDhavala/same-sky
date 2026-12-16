# Status

Last updated 2026-12-15, evening. Update this file at the end of every work session.

## Where we are
Phase 3 of `PLAN.md`: make the AI fail like a person. The bar: adding AI risk to board features gains at least 0.03
AUC, with the 95% interval above zero.

- **002, untrained AI:** no signal. Done.
- **003, AI trained on human games (`tuned-v2`), 50 games a board:** a miss. Gain +0.011 (-0.008 to +0.031). On its own
  the AI scores 0.667, the same as our best board-features model. Done.
- **004, PhotoBook trap:** cannot tell. Free models say yes too easily to play it properly. Done.
- **005, the same AI playing more steadily (temperature 0.3):** running.

## Running now
Kaggle job `steady-50`, in slot `-2`: 50 games on each of the 774 dev boards. When
`.venv/bin/python cloud/launch.py status` shows `same-sky-games-2` as COMPLETE:

1. `.venv/bin/python cloud/launch.py pull steady-50 -2`. Expect 38,700 games.
2. Read a few chats first.
3. `.venv/bin/python experiments/005-steadier-play/run.py steady-50`. Score it once, by the rules in that README.
4. Write it up there and in `FINDINGS.md`, hit or miss.

## After that
- If it passes: work out how to confirm it, and ask the owner before opening the locked test boards.
- If it misses: the plan's fallback is "why AI playtesters miss what confuses people". That changes what the project is
  about, so it is the owner's call. `compare.py` already sorts human and AI losses by type.

## Ask the owner before
Spending money or using a new API key, opening the locked test boards, contacting anyone, publishing the trained
model or anyone else's data, or changing what the project is about. Everything else: keep going.

## Lessons that cost us time
- Run a small trial and read the chats before any big run. A broken model once used 11 GPU hours.
- Kaggle gives 30 free GPU hours a week, resetting 2026-12-19 (UTC). Check with `.venv/bin/kaggle quota`. About 6 were
  left at 7:45pm on 2026-12-15, with `steady-50` still using them.
- Kaggle blocks us for a few minutes if we ask it things too often. Check every 4 minutes at most.
- The laptop is slow: about a minute per PhotoBook round. Use a short Kaggle trial instead (about 0.3 hours).
- Laptop tests are free: `web/make_games.py` plays the trained model on this machine.
- Trained models live in `data/models/` (not committed). The one to use is `data/models/tuned-v2/merged`.
