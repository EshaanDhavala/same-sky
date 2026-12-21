"""python run.py   Why does the AI miss the bar? Dev boards only, no new games. See README.md for the questions."""
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.special import expit, logit
from scipy.stats import norm
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import KFold

from samesky.boards import load_human_games
from samesky.compare import baseline_risk
from samesky.run import RUNS
from samesky.score import features

HERE, ROOT = Path(__file__).parent, Path(__file__).parents[2]
AIS = {"4B": "tuned-v2-50", "14B": "big-50"}
SIMS = 400
SHIFTS = {}
rng = np.random.default_rng(0)
human = load_human_games("dev")
failed = np.array([not g.won for g in human]).astype(int)
facts = np.array([features(g.board) for g in human])
base = baseline_risk(human)  # board-facts model trained on human train boards


def losses(tag):
    """One row per dev board, one column per game: 1 if the AI pair lost."""
    by = defaultdict(dict)
    for line in (RUNS / tag / f"{tag}.jsonl").open():
        g = json.loads(line)
        by[g["board"]][g["seed"]] = not g["won"]
    return np.array([[by[g.board.id][s] for s in range(50)] for g in human]).astype(float)


def calibrate(risk, outcome):
    """Rescale a risk score so it means a probability for this outcome (two numbers, fit on these boards)."""
    x = logit(np.clip(risk, 1e-3, 1 - 1e-3))[:, None]
    return LogisticRegression(C=1e6).fit(x, outcome).predict_proba(x)[:, 1]


def with_extra(q, s, draws):
    """True failure chances: q plus board-to-board variation of size s (on the log-odds scale) that q does not see.
    Shifted per board so that on average it is still q, so q stays a fair prediction."""
    key = (q.tobytes(), s)
    if key not in SHIFTS:
        z = norm.ppf((np.arange(64) + 0.5) / 64)
        SHIFTS[key] = np.array([brentq(lambda c: expit(logit(v) + c + s * z).mean() - v, -20, 20) for v in q]) if s else 0 * q
    return expit(logit(q) + SHIFTS[key] + s * draws)


def auc(y, r):
    return roc_auc_score(y, r)


def ai_world(L):
    """Treat one AI game per board as the outcome. The other 49 games are the best possible prediction."""
    n = L.shape[1]
    oracle = np.mean([auc(L[:, j], np.delete(L, j, 1).mean(1)) for j in range(n)])
    facts_human = np.mean([auc(L[:, j], base) for j in range(n)])
    facts_fit = []  # board facts fit to the AI's own losses, never seeing the board it scores or the game it predicts
    for j in range(5):
        target, pred = np.delete(L, j, 1).mean(1), np.zeros(len(L))
        for fit, held in KFold(5, shuffle=True, random_state=j).split(facts):
            pred[held] = ExtraTreesRegressor(600, min_samples_leaf=15, random_state=0, n_jobs=-1).fit(
                facts[fit], target[fit]).predict(facts[held])
        facts_fit.append(auc(L[:, j], pred))
    return oracle, facts_human, float(np.mean(facts_fit)), pred


def simulated_oracle(q, s, games, reps=20):
    """The same leave-one-out ceiling as ai_world, for made-up AI worlds with extra variation s, to find the s that
    reproduces the real one."""
    out = []
    for _ in range(reps):
        p = with_extra(q, s, rng.standard_normal(len(q)))
        L = rng.random((len(q), games)) < p[:, None]
        out.append(np.mean([auc(L[:, j], np.delete(L, j, 1).mean(1)) for j in range(0, games, 5)]))
    return float(np.mean(out))


result = {"boards": len(human), "human_fail_rate": round(float(failed.mean()), 3),
          "facts_auc": round(auc(failed, base), 3), "ai_world": {}}

# 1a. The AI world: ceiling measured directly.
extra = {}
for name, tag in AIS.items():
    L = losses(tag)
    oracle, facts_h, facts_ai, pred = ai_world(L)
    q = np.clip(pred, 0.02, 0.98)
    grid = np.arange(0, 2.01, 0.1)
    sims = [simulated_oracle(q, s, 50, reps=4) for s in grid]
    s_hat = float(np.interp(oracle, sims, grid)) if sims[0] < oracle < sims[-1] else None
    extra[name] = s_hat
    result["ai_world"][name] = {
        "ai_loss_rate": round(float(L.mean()), 3),
        "ceiling_auc": round(float(oracle), 3),
        "facts_auc_trained_on_people": round(float(facts_h), 3),
        "facts_auc_fit_to_this_ai": round(float(facts_ai), 3),
        "share_of_room_facts_cover": round((facts_ai - 0.5) / (oracle - 0.5), 2),
        "extra_variation_facts_miss": round(s_hat, 2) if s_hat is not None else None,
    }

# 1b + 2. People: simulated ceiling at a range of extra variation, and how often a perfect predictor passes the bar.
q = calibrate(base, failed)
se_bar = (0.047 - -0.004) / (2 * 1.96)  # the 95% interval width seen in 008, as a standard error
people = []
for s in sorted({0.0, 0.5, 1.0, 1.5, 2.0, *(round(v, 2) for v in extra.values() if v is not None)}):
    ceil, fact, gain = [], [], []
    for _ in range(SIMS // 4):
        p = with_extra(q, s, rng.standard_normal(len(q)))
        y = (rng.random(len(q)) < p).astype(int)
        ceil.append(auc(y, p))
        fact.append(auc(y, q))
        gain.append(ceil[-1] - fact[-1])
    gain = np.array(gain)
    people.append({"extra_variation": s, "ceiling_auc": round(float(np.mean(ceil)), 3),
                   "facts_auc": round(float(np.mean(fact)), 3),
                   "room_above_facts": round(float(gain.mean()), 3),
                   "perfect_predictor_passes_bar": round(float(np.mean((gain >= 0.03) & (gain - 1.96 * se_bar > 0))), 2)})
result["people_simulated"] = people
result["chance_to_pass_if_true_gain_is"] = {f"{g:+.3f}": round(float(norm.sf((0.03 - g) / se_bar)), 2)
                                           for g in (0.011, 0.022, 0.03, 0.04, 0.05)}

# 3. How games are lost.
load = lambda p: json.loads((ROOT / "experiments" / p).read_text())
r3, r8 = load("003-trained-on-human-games/result-tuned-v2-50.json"), load("008-bigger-ai/result.json")
result["loss_types"] = {"people": r8["human_loss_types"], "4B": next(iter(r3["setups"].values()))["ai_loss_types"],
                        "14B": r8["setups"]["big-50"]["ai_loss_types"]}

# 4. More games and a bigger model.
curve = {}
for name, tag in AIS.items():
    L = losses(tag)
    curve[name] = {k: round(float(np.mean([auc(failed, L[:, rng.permutation(50)[:k]].mean(1)) for _ in range(100)])), 3)
                   for k in (1, 5, 10, 25, 50)}
result["ai_alone_auc_by_games_per_board"] = curve

print(json.dumps(result, indent=2))
(HERE / "result.json").write_text(json.dumps(result, indent=2) + "\n")
