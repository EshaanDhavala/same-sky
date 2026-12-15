"""Scoring: how well does a prediction rank boards by whether people failed them?"""
import numpy as np
from scipy.stats import chi2
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold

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
    spots = np.array([[a[i].x, a[i].y] for i in shared])
    apart = np.hypot(*(spots[:, None] - spots[None]).transpose(2, 0, 1))[np.triu_indices(len(shared), 1)]
    alone = [a[i] for i in a if i not in shared] + [b[i] for i in b if i not in shared]
    first = shared[0]
    spread = [np.std([getattr(d, what) for d in view.values()]) for view in (a, b) for what in ("size", "shade")]
    return [float(v) for v in [
        len(shared),
        max(both),
        np.mean(both),
        max(lone, default=0.0),
        *sorted(abs(a[i].shade - 128) for i in shared)[-2:],
        *sorted(abs(a[i].size - 10) for i in shared)[-2:],
        max((abs(d.shade - 128) for d in alone), default=0),
        max((abs(d.size - 10) for d in alone), default=0),
        *spread,
        np.hypot(a[first].x - b[first].x, a[first].y - b[first].y),  # how far the two views are shifted
        apart.min(),
        apart.mean(),
    ]]


def failure_model():
    """The baseline every AI player has to beat. Picked as the strongest simple model on the dev boards."""
    return ExtraTreesClassifier(600, min_samples_leaf=15, random_state=0, n_jobs=-1)


def add_ai(base_risk, ai_risk, failed, rounds: int = 20):
    """Combine the baseline with AI risk. Each board is scored by a model that never saw its outcome."""
    logit = np.log(np.asarray(base_risk) / (1 - np.asarray(base_risk)))
    X, total = np.column_stack([logit, ai_risk]), np.zeros(len(failed))
    X = (X - X.mean(0)) / X.std(0).clip(1e-9)
    for r in range(rounds):
        for fit, held in StratifiedKFold(5, shuffle=True, random_state=r).split(X, failed):
            total[held] += LogisticRegression().fit(X[fit], failed[fit]).predict_proba(X[held])[:, 1]
    return total / rounds


def adds_signal(base_risk, ai_risk, failed) -> float:
    """p-value for "AI risk says nothing beyond the baseline". Cross-validated gains run slightly negative for a
    useless signal, so this is the fairer check for a small effect. Small means the AI does add something."""
    logit = np.log(np.asarray(base_risk) / (1 - np.asarray(base_risk)))
    both = np.column_stack([logit, ai_risk])
    fit = [LogisticRegression(alpha=1e-6, max_iter=2000).fit(X, failed).predict_proba(X)[:, 1] for X in (both[:, :1], both)]
    small, full = (2 * log_loss(failed, p, normalize=False) for p in fit)
    return float(chi2.sf(max(0.0, small - full), 1))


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
