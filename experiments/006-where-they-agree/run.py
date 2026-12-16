"""python run.py   Do AI pairs and people find the same boards hard, and for the same reasons? Looking around, not a test."""
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

from samesky.boards import load_human_games
from samesky.compare import baseline_risk
from samesky.run import RUNS
from samesky.score import features

NAMES = {0: "shared dots", 1: "most distinct shared dot", 3: "most distinct unshared dot", 8: "most extreme unshared shade",
         14: "how far the views are shifted", 15: "gap between closest shared dots"}
human = load_human_games("dev")
failed = np.array([not g.won for g in human]).astype(int)
base = baseline_risk(human)
facts = np.array([features(g.board) for g in human])


def losses(tag):
    """One row per board, one column per game: 1 if the AI pair lost."""
    by = defaultdict(dict)
    for line in (RUNS / tag / f"{tag}.jsonl").open():
        g = json.loads(line)
        by[g["board"]][g["seed"]] = not g["won"]
    return np.array([[by[g.board.id][s] for s in range(50)] for g in human]).astype(float)


result = {"human_vs_board_fact": {n: round(float(spearmanr(facts[:, i], failed)[0]), 2) for i, n in NAMES.items()}, "ai": {}}
for tag in ("tuned-v2-50", "steady-50"):
    L = losses(tag)
    risk, half = L.mean(1), np.corrcoef(L[:, ::2].mean(1), L[:, 1::2].mean(1))[0, 1]
    result["ai"][tag] = {
        "reliability_with_50_games": round(2 * half / (1 + half), 2),
        "correlation_with_board_features_model": round(float(np.corrcoef(risk, base)[0, 1]), 2),
        "ai_vs_board_fact": {n: round(float(spearmanr(facts[:, i], risk)[0]), 2) for i, n in NAMES.items()},
        "human_fail_rate_from_safest_to_riskiest_fifth": [
            round(float(failed[part].mean()), 2) for part in np.array_split(np.argsort(risk, kind="stable"), 5)],
    }
print(json.dumps(result, indent=2))
(Path(__file__).parent / "result.json").write_text(json.dumps(result, indent=2) + "\n")
