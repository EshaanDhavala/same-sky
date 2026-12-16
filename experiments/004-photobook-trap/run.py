"""python run.py trial|main   Score the saved rounds next to what people did on the same rounds."""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from samesky.photobook import PROMPT_VERSION, load_rounds
from samesky.run import RUNS

KINDS = ("shared_both_decide", "shared_only_one_decides", "different")
which = sys.argv[1]
rounds, human = load_rounds()
games = [json.loads(line) for line in (RUNS / "004" / f"{which}-{PROMPT_VERSION}.jsonl").open()]
finished = [g for g in games if g["finished"]]
played = {g["round"] for g in finished}
by_id = {r.id: r for r in rounds if r.id in played}

ai = defaultdict(list)
for g in finished:
    for key, says_shared in g["marks"].items():
        me, photo = int(key[0]), key[2:]
        ai[g["round"], me, photo].append(says_shared != (photo in by_id[g["round"]].photos[1 - me]))


def tables(wrong):
    """Per round: how many decisions of each kind, and how many were wrong."""
    n, bad = np.zeros((len(by_id), 3)), np.zeros((len(by_id), 3))
    place = {rid: i for i, rid in enumerate(by_id)}
    for (rid, me, photo), errors in wrong.items():
        if rid in place:
            k = KINDS.index(by_id[rid].kind(me, photo))
            n[place[rid], k] += len(errors)
            bad[place[rid], k] += sum(errors)
    return n, bad


def summary(wrong):
    n, bad = tables(wrong)
    rng, gaps = np.random.default_rng(0), []
    for _ in range(2000):  # redraw whole rounds, because one round's decisions hang together
        i = rng.integers(0, len(n), len(n))
        rate = bad[i].sum(0) / n[i].sum(0).clip(1)
        gaps.append(rate[1] - rate[0])
    rate = bad.sum(0) / n.sum(0).clip(1)
    return {"wrong": {k: round(float(r), 3) for k, r in zip(KINDS, rate)}, "decisions": dict(zip(KINDS, map(int, n.sum(0)))),
            "trap_gap_and_95": [round(float(v), 3) for v in (rate[1] - rate[0], *np.percentile(gaps, [2.5, 97.5]))]}


trap = [k for k in ai if by_id[k[0]].kind(k[1], k[2]) == KINDS[1]]
result = {
    "rounds": len(by_id), "games": len(games), "unfinished": len(games) - len(finished),
    "messages_per_round": round(float(np.mean([len(g["chat"]) for g in finished])), 2),
    "people": summary(human), "ai": summary(ai),
    "trap_photos": len(trap),
    "trap_photo_correlation": round(float(np.corrcoef([np.mean(ai[k]) for k in trap], [np.mean(human[k]) for k in trap])[0, 1]), 3),
}
print(json.dumps(result, indent=2))
if which == "main":
    (Path(__file__).parent / "result.json").write_text(json.dumps(result, indent=2) + "\n")
