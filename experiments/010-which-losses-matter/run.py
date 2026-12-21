"""python run.py   Does counting only one kind of AI loss predict human failure better? Dev boards, a look, not a test."""
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from samesky.boards import load_human_games
from samesky.compare import baseline_risk
from samesky.run import RUNS
from samesky.score import add_ai, auc, paired_gain

AIS = {"4B": "tuned-v2-50", "14B": "big-50"}
human = load_human_games("dev")
failed = np.array([not g.won for g in human]).astype(int)
base = baseline_risk(human)
shared = {g.board.id: g.board.shared for g in human}


def rates(tag):
    """Per board: share of games lost in each way."""
    count = defaultdict(lambda: np.zeros(4))  # games, any loss, confused about what is shared, same area other star
    for line in (RUNS / tag / f"{tag}.jsonl").open():
        g = json.loads(line)
        c = count[g["board"]]
        c[0] += 1
        if not g["won"]:
            hits = sum(p in shared[g["board"]] for p in g["picks"])
            c[1] += 1
            c[2 if hits < 2 else 3] += 1
    return {k: np.array([count[g.board.id][i] / count[g.board.id][0] for g in human])
            for i, k in ((1, "all_losses"), (2, "confused_about_shared"), (3, "same_area_other_star"))}


result = {"boards": len(human), "facts_auc": round(auc(failed, base), 3), "ai": {}}
for name, tag in AIS.items():
    result["ai"][name] = {}
    for kind, risk in rates(tag).items():
        g, lo, hi = paired_gain(failed, add_ai(base, risk, failed), base)
        result["ai"][name][kind] = {"share_of_games": round(float(risk.mean()), 3), "alone_auc": round(auc(failed, risk), 3),
                                    "gain_and_95": [round(g, 3), round(lo, 3), round(hi, 3)]}
print(json.dumps(result, indent=2))
(Path(__file__).parent / "result.json").write_text(json.dumps(result, indent=2) + "\n")
