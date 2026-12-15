# Status

Last updated 2026-12-15, evening. Update this file at the end of every work session.

## Where we are
Phase 3 of `PLAN.md`: make the AI fail like a person.

- **002, untrained AI:** no signal. Done.
- **003, AI trained on human games (`tuned-v2`):** a small real signal, but it misses our bar. AI risk alone scores
  AUC 0.631. Adding it to the baseline gains +0.003, and the bar is +0.03 with the interval above zero.
- With only 10 games a board the AI's risk is about 58% reliable, so it is playing 50 a board.

## Running now
Kaggle job `tuned-v2-50`, in slot `-2`: the same model and 774 dev boards, 50 fresh games each. When
`.venv/bin/python cloud/launch.py status` shows `same-sky-games-2` as COMPLETE:

1. `.venv/bin/python cloud/launch.py pull tuned-v2-50 -2`. Expect up to 38,700 games. It has a 3-hour limit, so
   there may be fewer. If so, say so in the write-up.
2. Read a few chats first, to be sure they look normal.
3. `.venv/bin/python experiments/003-trained-on-human-games/run.py tuned-v2-50`. Score it once. The rules were
   fixed beforehand in that folder's README.
4. Write it up in that README and in `FINDINGS.md`, hit or miss.

## After that
- If the gain is close to or above the bar: work out how to confirm it, and ask the owner before opening the locked
  test boards. They can be opened only once.
- If not: the plan's fallback is "why AI playtesters miss what confuses people". `compare.py` already sorts human
  and AI losses by type.
- A bigger model might play more like people (ours wins 50%, people win 78%). That may need paid GPUs, so ask first.
- Still to do in phase 3: the PhotoBook trap side test.

## Ask the owner before
Spending money or using a new API key, opening the locked test boards, contacting anyone, publishing the trained
model or anyone else's data, or changing what the project is about. Everything else: keep going.

## Lessons that cost us time
- Run a small trial and read the chats before any big run. A broken model once used 11 GPU hours.
- Kaggle gives 30 free GPU hours a week, resetting 2026-12-19 (UTC). Check with `.venv/bin/kaggle quota`. About 8.5 were
  left when this was written, with the run above still going.
- Laptop tests are free: `web/make_games.py` plays the trained model on this machine.
- Trained models live in `data/models/` (not committed). The one to use is `data/models/tuned-v2/merged`.
