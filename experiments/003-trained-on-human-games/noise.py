"""How steady is AI risk with 10 games a board, and would more games help? Looked at after the main result."""
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from samesky.boards import load_human_games
from samesky.run import RUNS
from samesky.score import auc

human = load_human_games("dev")
failed = np.array([not g.won for g in human]).astype(int)
shared = np.array([len(g.board.shared) for g in human])
lost = defaultdict(dict)
for line in (RUNS / "tuned-v2" / "tuned-v2.jsonl").open():
    g = json.loads(line)
    lost[g["board"]][g["seed"]] = not g["won"]
L = np.array([[lost[g.board.id][s] for s in range(10)] for g in human]).astype(float)
rng = np.random.default_rng(0)
halves, by_games = [], defaultdict(list)
for _ in range(300):
    order = rng.permutation(10)
    halves.append(np.corrcoef(L[:, order[:5]].mean(1), L[:, order[5:]].mean(1))[0, 1])
    for k in (1, 2, 5, 10):
        by_games[k].append(auc(failed, L[:, order[:k]].mean(1)))
half = float(np.mean(halves))
result = {
    "split_half_correlation": round(half, 3),
    "reliability_with_10_games": round(2 * half / (1 + half), 3),
    "auc_by_games_per_board": {k: round(float(np.mean(v)), 3) for k, v in by_games.items()},
    "fail_rate_by_shared_dots": {int(n): {"human": round(float(failed[shared == n].mean()), 3),
                                          "ai": round(float(L[shared == n].mean()), 3),
                                          "boards": int((shared == n).sum()),
                                          "auc_inside_group": round(auc(failed[shared == n], L[shared == n].mean(1)), 3)}
                                 for n in np.unique(shared)},
    "human_fail_rate_by_ai_risk": {name: round(float(failed[part].mean()), 3) for name, part in zip(
        ("safest_third", "middle", "riskiest_third"), np.array_split(np.argsort(L.mean(1), kind="stable"), 3))},
}
print(json.dumps(result, indent=2))
(Path(__file__).parent / "noise.json").write_text(json.dumps(result, indent=2) + "\n")
