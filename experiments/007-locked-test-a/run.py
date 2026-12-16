"""SAMESKY_OPEN_TEST=test-a python run.py   (after: python cloud/launch.py pull locked-a -2). Scored once."""
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from samesky.boards import load_human_games
from samesky.compare import report
from samesky.run import RUNS
from samesky.score import auc

TAG = "locked-a"
out = Path(__file__).parent / "result.json"
if out.exists():
    raise SystemExit("Already scored. This half can only be used once.")
human = load_human_games("test-a")
result = report(TAG, [TAG], human)

failed, lost = np.array([not g.won for g in human]).astype(int), defaultdict(list)
for line in (RUNS / TAG / f"{TAG}.jsonl").open():
    g = json.loads(line)
    if g["finished"]:
        lost[g["board"]].append(not g["won"])
risk, rng, aucs = np.array([np.mean(lost[g.board.id]) for g in human]), np.random.default_rng(0), []
while len(aucs) < 2000:
    i = rng.integers(0, len(failed), len(failed))
    if 0 < failed[i].sum() < len(i):
        aucs.append(auc(failed[i], risk[i]))
result["ai_alone_auc_and_95"] = [round(float(v), 3) for v in (auc(failed, risk), *np.percentile(aucs, [2.5, 97.5]))]
result["human_fail_rate_from_safest_to_riskiest_fifth"] = [
    round(float(failed[part].mean()), 3) for part in np.array_split(np.argsort(risk, kind="stable"), 5)]
print(json.dumps(result, indent=2))
out.write_text(json.dumps(result, indent=2) + "\n")
