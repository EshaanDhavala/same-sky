# Same Sky

**Can AI players predict which co-op puzzles people will fail?** I trained a small language model on real human games,
had two copies of it play each other thousands of times, and checked whether the puzzles it fails are the ones people fail.

**[Play it and see the result](https://eshaandhavala.github.io/same-sky/)** · [Play with a friend](https://eshaandhavala.github.io/same-sky/friend.html)

![Two overlapping views of the same sky, with one shared star circled by both players](web/og.png)

## The result

Tested once on 737 locked boards the AI had never seen, 50 games each, with the rules written down first.

- **The AI's failures predict human failures.** People failed 10% of the fifth of boards the AI found safest and 49% of
  the fifth it found riskiest. AUC 0.695 (95% 0.651 to 0.736), where 0.5 is guessing.
- **It missed the bar I set.** Simple facts about a board, like how many stars both players share, already score 0.682.
  Adding the AI to them gained +0.020 (95% -0.004 to +0.044). I needed +0.03 with the whole interval above zero.
  A 3x bigger model (Qwen3 14B) did a little better on practice boards, +0.022, and also missed.
- **Why it misses.** Each board was played by one pair of people, so its outcome is partly luck. If people vary like
  the AI does, even a perfect predictor could add only about +0.045 over board facts, and with 774 boards a real gain
  of +0.022 passes my bar about 1 time in 4. The AI also loses differently: it more often finds the shared stars, then
  picks a different one.

[Locked test](experiments/007-locked-test-a/README.md) · [Why it misses](experiments/009-why-it-misses/README.md) · [Everything measured so far](docs/FINDINGS.md), misses included

## The puzzle

Two players see overlapping parts of the same sky, shifted so directions don't match. They can only chat. Each picks a
star, and they win if it is the same one. It is the task from [OneCommon](https://github.com/Alab-NII/onecommon)
(Udagawa and Aizawa), where 6,760 human games give real outcomes to predict.

## How it works

```
human games ──> fine-tune Qwen3 4B ──> AI pairs play each board 50 times ──> share lost = "AI risk"
                (Kaggle, free GPUs)                                                  │
board facts ──> baseline model ─────────────────────────────────> does AI risk add anything?
                                                                                     │
                                                              compare with which boards people failed
```

| Where | What |
|---|---|
| `src/samesky/` | Boards, what a player sees, the AI players, the game loop, scoring |
| `experiments/` | One numbered folder per experiment: question, rules set beforehand, script, result |
| `cloud/` | Trains and plays on Kaggle's free GPUs |
| `web/` | The website. Plain HTML, CSS and JS, no build step |
| `docs/` | [Plan](docs/PLAN.md), [decisions](docs/DECISIONS.md), [findings](docs/FINDINGS.md), [status](docs/STATUS.md) |

## Run it

```bash
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/pytest                              # tests, no data needed
python3 -m http.server -d web                 # the website, at localhost:8000
```

The human games and the trained model are not in this repo, because the original data has no license. Every sky on the
website is one I generated, and every chat there was written by the AI.

## Status

The project is now about why this doesn't work, using the data I already have. A bigger AI was the last model I planned
to try, so the other 734 locked boards stay locked. A test with real players on new skies would measure how much
people's luck varies, which is the biggest unknown left. The whole project has cost $0 so far.
