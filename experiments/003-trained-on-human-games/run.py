"""python run.py TAG   (after: python cloud/launch.py pull TAG -2). TAG is tuned-v2 or tuned-v2-50."""
import json
import sys
from pathlib import Path

from samesky.boards import load_human_games
from samesky.compare import report

model = sys.argv[1]
result = report(model, [model], load_human_games("dev"))
print(json.dumps(result, indent=2))
(Path(__file__).parent / f"result-{model}.json").write_text(json.dumps(result, indent=2) + "\n")
