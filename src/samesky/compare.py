"""Compare AI pairs with human pairs on the same boards."""
import json
from collections import defaultdict

import numpy as np

from .boards import HumanGame, load_human_games
from .run import RUNS
from .score import add_ai, adds_signal, auc, failure_model, features, paired_gain


def baseline_risk(human: list[HumanGame]) -> np.ndarray:
    train = load_human_games("train")
    fitted = failure_model().fit([features(g.board) for g in train], [not g.won for g in train])
    return fitted.predict_proba([features(g.board) for g in human])[:, 1]


def loss_types(lost: list[tuple[frozenset, list[str]]]) -> dict[str, float]:
    """Of the lost games: how many of the two picks were dots both players could see?"""
    names = {2: "both_shared_but_different", 1: "one_pick_not_shared", 0: "neither_pick_shared"}
    hits = [sum(p in shared for p in picks) for shared, picks in lost]
    return {name: round(float(np.mean([h == n for h in hits])), 3) for n, name in names.items()} if hits else {}


def human_losses(human: list[HumanGame]) -> dict[str, float]:
    last_picks = [(g, {e["player"]: e["data"] for e in g.events if e["action"] == "select"}) for g in human if not g.won]
    return loss_types([(g.board.shared, list(picks.values())) for g, picks in last_picks])


def compare(tag: str, name: str, human: list[HumanGame], base: np.ndarray) -> dict | None:
    """Everything we report about one AI setup. None if some board has no finished game."""
    path = RUNS / tag / f"{name}.jsonl"
    games = [json.loads(line) for line in path.read_text().splitlines() if line] if path.exists() else []
    finished = [g for g in games if g["finished"]]  # a broken-off game is a bug, not a failed puzzle
    lost, boards = defaultdict(list), {g.board.id: g.board for g in human}
    for g in finished:
        lost[g["board"]].append(not g["won"])
    if missing := sum(not lost[b] for b in boards):
        print(f"{name}: {missing} boards have no finished game, skipping")
        return None
    failed = np.array([not g.won for g in human]).astype(int)
    risk = np.array([np.mean(lost[g.board.id]) for g in human])
    both = add_ai(base, risk, failed)
    return {
        "games": len(games),
        "unfinished": len(games) - len(finished),
        "ai_win_rate": round(float(np.mean([g["won"] for g in finished])), 3),
        "messages_per_game": round(float(np.mean([g["messages"] for g in finished])), 2),
        "ai_risk_alone_auc": round(auc(failed, risk), 3),
        "features_plus_ai_auc": round(auc(failed, both), 3),
        "gain_and_95": [round(v, 3) for v in paired_gain(failed, both, base)],
        "p_value_ai_adds_signal": round(adds_signal(base, risk, failed), 4),
        "ai_loss_types": loss_types([(boards[g["board"]].shared, g["picks"]) for g in finished if not g["won"]]),
    }


def report(tag: str, names: list[str], human: list[HumanGame]) -> dict:
    base, failed = baseline_risk(human), [not g.won for g in human]
    return {
        "boards": len(human),
        "human_fail_rate": round(float(np.mean(failed)), 3),
        "features_auc": round(auc(failed, base), 3),
        "human_loss_types": human_losses(human),
        "setups": {n: r for n in names if (r := compare(tag, n, human, base))},
    }
