# Same Sky

AI pairs play a co-op puzzle so we can predict which puzzles human pairs will fail.
Read `docs/PLAN.md` before starting work. This file is only a map.

## Where things are
- `docs/PLAN.md`: goal, phases, pass/fail gates, budget
- `docs/DECISIONS.md`: what we chose and why. Add an entry for every real choice.
- `docs/FINDINGS.md`: numbers we have measured, and how to rerun them
- `checks/`: feasibility scripts from planning. Run from the repo root.
- `data/`: never committed. Raw downloads in `data/raw/`, game transcripts in `data/runs/`.

- `src/samesky/`: boards, perception, players, game loop, budget, scoring, runner
- `experiments/NNN-name/`: one folder per experiment, with its question, script and result
- `web/`: the replay viewer (plain HTML, CSS and JS)

Setup: `python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"`. Test: `.venv/bin/pytest`.
Local model: `llama-server -m data/models/qwen3.5-4B.gguf --port 8099 -c 24576 -np 8 -ngl 99 --jinja`

## Rules
- Never score on the locked test boards until PLAN.md says so. Tune on dev only.
- Every paid run needs a dollar cap in code and prints its estimated cost first.
- Save every transcript with its model, prompt version, seed and board id.
- Never edit a finished experiment folder. Start a new number.
- Report misses as plainly as wins. No number goes in the README without a script behind it.
- Do not redistribute the PhotoBook or OneCommon data. Neither repo lists a license.
- No names or contact details from human players, anywhere.
