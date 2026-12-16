"""How often does the AI win at each temperature, on 200 boards we made? Uses no human results.

    python cloud/launch.py pull temps -2, then python pick_temperature.py
"""
import json
from pathlib import Path

from samesky.run import RUNS

PEOPLE = 0.78
rows = {}
for t in ("0.7", "0.5", "0.3", "0.1"):
    games = [json.loads(line) for line in (RUNS / "temps" / f"t{t}.jsonl").open()]
    done = [g for g in games if g["finished"]]
    rows[t] = {"games": len(games), "finished": len(done), "win_rate": round(sum(g["won"] for g in done) / len(done), 3),
               "messages": round(sum(g["messages"] for g in done) / len(done), 2)}
result = {"by_temperature": rows, "chosen": min(rows, key=lambda t: abs(rows[t]["win_rate"] - PEOPLE))}
print(json.dumps(result, indent=2))
(Path(__file__).parent / "temperature.json").write_text(json.dumps(result, indent=2) + "\n")
