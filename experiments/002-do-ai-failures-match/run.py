"""python run.py qwen3.5-4B   (after: python cloud/launch.py pull 002)"""
import json
import sys
from pathlib import Path

from samesky.boards import load_human_games
from samesky.compare import report

model = sys.argv[1]
names = [f"{model}-{setup}" for setup in ("plain", "human-prompt", "blurry")]
result = report("002", names, load_human_games("dev")[:240])
print(json.dumps(result, indent=2))
(Path(__file__).parent / f"result-{model}.json").write_text(json.dumps(result, indent=2) + "\n")
