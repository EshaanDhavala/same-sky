"""python run.py   (after pulling big-50a and big-50b). Scored once, on dev boards."""
import json
from pathlib import Path

from samesky.boards import load_human_games
from samesky.compare import report
from samesky.run import RUNS

TAG = "big-50"
out = Path(__file__).parent / "result.json"
if out.exists():
    raise SystemExit("Already scored.")
games = [json.loads(line) for half in "ab" for line in (RUNS / f"{TAG}{half}" / f"{TAG}{half}.jsonl").open()]
assert len({(g["board"], g["seed"]) for g in games}) == len(games), "the two halves repeat some games"
(RUNS / TAG).mkdir(exist_ok=True)
(RUNS / TAG / f"{TAG}.jsonl").write_text("".join(json.dumps(g) + "\n" for g in games))
result = report(TAG, [TAG], load_human_games("dev"))
print(json.dumps(result, indent=2))
out.write_text(json.dumps(result, indent=2) + "\n")
