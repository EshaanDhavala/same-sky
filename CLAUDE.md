# Same Sky

AI pairs play a co-op puzzle so we can predict which puzzles human pairs will fail.
Read `docs/PLAN.md` before starting work. This file is only a map.

## Where things are
- `docs/PLAN.md`: goal, phases, pass/fail gates, budget
- `docs/DECISIONS.md`: what we chose and why. Add an entry for every real choice.
- `docs/FINDINGS.md`: numbers we have measured, and how to rerun them
- `checks/`: feasibility scripts from planning. Run from the repo root.
- `data/`: never committed. Raw downloads in `data/raw/`, game transcripts in `data/runs/`.

Created when first needed: `src/samesky/` (game, agents, scoring), `experiments/NNN-name/`
(one folder per experiment: question, config, result), `tests/`, `web/`.

## Rules
- Never score on the locked test boards until PLAN.md says so. Tune on dev only.
- Every paid run needs a dollar cap in code and prints its estimated cost first.
- Save every transcript with its model, prompt version, seed and board id.
- Never edit a finished experiment folder. Start a new number.
- Report misses as plainly as wins. No number goes in the README without a script behind it.
- Do not redistribute the PhotoBook or OneCommon data. Neither repo lists a license.
- No names or contact details from human players, anywhere.
