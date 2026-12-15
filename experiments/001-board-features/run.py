"""How well do simple board facts predict which boards people fail? Fit on train, score on dev."""
import json
from pathlib import Path

import numpy as np

from samesky.boards import load_human_games
from samesky.score import auc, failure_model, features

train, dev = load_human_games("train"), load_human_games("dev")
X, y = np.array([features(g.board) for g in train]), np.array([not g.won for g in train])
Xd, yd = np.array([features(g.board) for g in dev]), np.array([not g.won for g in dev])
rng = np.random.default_rng(0)


def interval(risk):
    draws = [rng.integers(0, len(yd), len(yd)) for _ in range(2000)]
    return [round(float(v), 3) for v in np.percentile([auc(yd[i], risk[i]) for i in draws], [2.5, 97.5])]


full = failure_model().fit(X, y).predict_proba(Xd)[:, 1]
result = {
    "train_boards": len(y),
    "dev_boards": len(yd),
    "dev_fail_rate": round(float(yd.mean()), 3),
    "auc_shared_count_only": round(auc(yd, -Xd[:, 0]), 3),
    "auc_all_features": round(auc(yd, full), 3),
    "auc_all_features_95": interval(full),
}
print(json.dumps(result, indent=2))
(Path(__file__).parent / "result.json").write_text(json.dumps(result, indent=2) + "\n")
