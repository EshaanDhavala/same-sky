"""Scoring: how well does a prediction rank boards by whether people failed them?"""
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .boards import Board


def features(board: Board) -> list[float]:
    """Simple facts about a board: how much is shared and how easy the shared dots are to single out."""
    a, b = ({d.id: d for d in v} for v in board.views)
    shared = sorted(board.shared)

    def gap(view, i):
        me = view[i]
        return min(
            (((me.size - d.size) / 4) ** 2 + ((me.shade - d.shade) / 75) ** 2) ** 0.5
            for j, d in view.items()
            if j != i
        )

    both = [min(gap(a, i), gap(b, i)) for i in shared]
    lone = [gap(a, i) for i in a if i not in shared] + [gap(b, i) for i in b if i not in shared]
    return [
        len(shared),
        max(both),
        float(np.mean(both)),
        max(abs(a[i].shade - 128) for i in shared),
        max(abs(a[i].size - 10) for i in shared),
        max(lone, default=0.0),
    ]


def failure_model():
    return make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))


def auc(failed, risk) -> float:
    return float(roc_auc_score(failed, risk))


def paired_gain(failed, risk_new, risk_old, reps: int = 2000, seed: int = 0):
    """AUC gain of new over old on the same boards, with a 95% bootstrap interval."""
    failed, risk_new, risk_old = map(np.asarray, (failed, risk_new, risk_old))
    rng, gains = np.random.default_rng(seed), []
    while len(gains) < reps:
        i = rng.integers(0, len(failed), len(failed))
        if 0 < failed[i].sum() < len(i):
            gains.append(roc_auc_score(failed[i], risk_new[i]) - roc_auc_score(failed[i], risk_old[i]))
    low, high = np.percentile(gains, [2.5, 97.5])
    return auc(failed, risk_new) - auc(failed, risk_old), float(low), float(high)
