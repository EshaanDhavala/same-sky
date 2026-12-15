import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.model_selection import StratifiedKFold

from samesky.boards import load_human_games
from samesky.perception import Eyes
from samesky.players import Setup
from samesky.run import RUNS, run
from samesky.score import auc, failure_model, features, paired_gain

HERE, TAG, BOARDS, REPEATS = Path(__file__).parent, "002", 240, 3
action, model = sys.argv[1], sys.argv[2]
human = load_human_games("dev")[:BOARDS]
SETUPS = [
    Setup(f"{model}-plain", model=model, thinking=False),
    Setup(f"{model}-human-prompt", model=model, thinking=False, human_style=True),
    Setup(f"{model}-blurry", model=model, thinking=False, eyes=Eyes(1.0, 18, 7)),
]

if action == "play":
    for setup in SETUPS:
        run(setup, [g.board for g in human], REPEATS, cap=2.0, tag=TAG, parallel=8)

failed = np.array([not g.won for g in human]).astype(int)
X = np.array([features(g.board) for g in human])


def cross_val_risk(columns):
    risk = np.zeros(len(failed))
    for fit, held in StratifiedKFold(5, shuffle=True, random_state=0).split(columns, failed):
        risk[held] = failure_model().fit(columns[fit], failed[fit]).predict_proba(columns[held])[:, 1]
    return risk


base = cross_val_risk(X)
result = {"boards": len(failed), "human_fail_rate": round(float(failed.mean()), 3),
          "features_auc": round(auc(failed, base), 3), "setups": {}}
for setup in SETUPS:
    path = RUNS / TAG / f"{setup.name}.jsonl"
    games = [json.loads(line) for line in path.open()] if path.exists() else []
    lost = defaultdict(list)
    finished = [g for g in games if g["finished"]]  # a broken-off game is a bug, not a failed puzzle
    for g in finished:
        lost[g["board"]].append(not g["won"])
    if any(not lost[g.board.id] for g in human):
        print(f"{setup.name}: not every board has been played yet, skipping")
        continue
    risk = np.array([np.mean(lost[g.board.id]) for g in human])
    both = cross_val_risk(np.column_stack([X, risk]))
    gain = paired_gain(failed, both, base)
    result["setups"][setup.name] = {
        "games": len(games),
        "unfinished": len(games) - len(finished),
        "ai_win_rate": round(float(np.mean([g["won"] for g in finished])), 3),
        "messages_per_game": round(float(np.mean([g["messages"] for g in finished])), 2),
        "ai_risk_alone_auc": round(auc(failed, risk), 3),
        "features_plus_ai_auc": round(auc(failed, both), 3),
        "gain_and_95": [round(v, 3) for v in gain],
    }
print(json.dumps(result, indent=2))
(HERE / f"result-{model}.json").write_text(json.dumps(result, indent=2) + "\n")
