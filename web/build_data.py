"""Build the website's data from saved AI games on boards we made ourselves. No human games or chats go in.

    python web/build_data.py show 3000     after: python cloud/launch.py pull show -2

Writes web/data/boards.json and web/data/results.json. Games are the first few on every board, not picked highlights.
A game is only left out if a message is rude, looks like personal information, or copies a longer human message word
for word (we may not republish the human data). The script prints how many that was.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from samesky.boards import generate_board, load_human_games
from samesky.run import RUNS
from samesky.score import auc

OUT = Path(__file__).parent / "data"
KEEP = 3  # games shown per board
RUDE = re.compile(r"\b(fuck\w*|shit\w*|bitch\w*|ass|asshole|dick\w*|cunt|damn\w*|hell|crap\w*|sex\w*|boob\w*|tit|tits|nipple\w*|penis|"
                  r"stupid|idiot\w*|dumb\w*|moron\w*|retard\w*|gay|fag\w*|nigg\w*|kill\w*|hate)\b", re.I)
PERSONAL = re.compile(r"@|https?:|www\.|\d{5,}|\bmy name\b|\bi'?m from\b|\bname is\b|\bmturk\b|\bturk\w*\b|\bworker\b|\bhit\b|\bhits\b|"
                      r"\b(facebook|instagram|email|phone|reddit|requester)\b", re.I)
COPY_LENGTH = 45  # short lines like "yes I see that, pick it" are bound to repeat


def screen(games, human_lines):
    why = Counter()
    for g in games:
        said = [e["data"] for e in g["events"] if e["action"] == "message"]
        g["drop"] = ("rude" if any(RUDE.search(m) for m in said) else "personal" if any(PERSONAL.search(m) for m in said)
                     else "copied" if any(len(m) >= COPY_LENGTH and norm(m) in human_lines for m in said) else "")
        why[g["drop"] or "fine"] += 1
    return dict(why)


def norm(text):
    return re.sub(r"\W+", " ", text.lower()).strip()


def boards_file(tag, first):
    by_board = defaultdict(list)
    for line in (RUNS / tag / f"{tag}.jsonl").open():
        g = json.loads(line)
        if g["finished"]:
            by_board[g["board"]].append(g)
    human_lines = {norm(line) for split in ("train", "dev") for game in load_human_games(split)
                   for e in game.events if e["action"] == "message" for line in [e["data"]] if len(line) >= COPY_LENGTH}
    print("screened:", screen([g for gs in by_board.values() for g in gs], human_lines))
    out = []
    for seed in range(first, first + len(by_board)):
        board = generate_board(seed, 4 + seed % 3)
        games = sorted(by_board[board.id], key=lambda g: g["seed"])
        place = [{d.id: i for i, d in enumerate(v)} for v in board.views]
        picks = [[0] * 7, [0] * 7]
        for g in games:
            for side in (0, 1):
                picks[side][place[side][g["picks"][side]]] += 1
        shown = [g for g in games if not g["drop"]][:KEEP]
        out.append({
            "n": seed,
            "v": [[[int(d.id), d.x, d.y, d.size, d.shade] for d in v] for v in board.views],
            "won": sum(g["won"] for g in games), "of": len(games), "picks": picks,
            "games": [{"e": [[e["player"], e["data"] if e["action"] == "message" else int(e["data"])] for e in g["events"]]}
                      for g in shown]})
    (OUT / "boards.json").write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False))
    rates = np.array([b["won"] / b["of"] for b in out])
    print(len(out), "boards,", sum(b["of"] for b in out), "games, win rate", rates.mean().round(3),
          "range", rates.min(), rates.max(), "fewest shown", min(len(b["games"]) for b in out))
    return {"boards": len(out), "games": sum(b["of"] for b in out), "win_rate": round(float(rates.mean()), 3)}


def more_games_help():
    """How AUC on the dev boards climbs with the number of AI games per board. Totals only."""
    human = load_human_games("dev")
    failed, lost = np.array([not g.won for g in human]).astype(int), defaultdict(dict)
    for line in (RUNS / "tuned-v2-50" / "tuned-v2-50.jsonl").open():
        g = json.loads(line)
        lost[g["board"]][g["seed"]] = not g["won"]
    L = np.array([[lost[g.board.id][s] for s in range(50)] for g in human]).astype(float)
    rng = np.random.default_rng(0)
    return [[k, round(float(np.mean([auc(failed, L[:, rng.permutation(50)[:k]].mean(1)) for _ in range(200 if k < 50 else 1)])), 3)]
            for k in (1, 2, 3, 5, 10, 20, 35, 50)]


def why(big, r):
    """Experiment 009, on the dev boards: room above board facts, the chance to pass, and how games are lost."""
    like_ai = r["ai_world"]["14B"]["extra_variation_facts_miss"]
    best = next(p for p in r["people_simulated"] if p["extra_variation"] == like_ai)
    return {"facts": big["features_auc"], "with_ai": big["setups"]["big-50"]["features_plus_ai_auc"],
            "bar": round(big["features_auc"] + 0.03, 3), "best": best["ceiling_auc"], "extra_variation": like_ai,
            "pass": [[float(g), c] for g, c in r["chance_to_pass_if_true_gain_is"].items()],
            "lost": {"people": r["loss_types"]["people"], "ai": r["loss_types"]["14B"]}}


def results_file(site):
    root = Path(__file__).parents[1] / "experiments"
    load = lambda p: json.loads((root / p).read_text())
    locked = load("007-locked-test-a/result.json")
    run = lambda r: next(iter(r["setups"].values()))
    tries = [("Untrained AI", run(load("002-do-ai-failures-match/result-qwen3.5-4B.json")), 240),
             ("Trained on human games", run(load("003-trained-on-human-games/result-tuned-v2-50.json")), 774),
             ("Same AI, less random", run(load("005-steadier-play/result.json") if (root / "005-steadier-play/result.json").exists()
                                           else load("005-steadier-play/result-steady-50.json")), 774),
             ("Bigger AI (14B)", run(load("008-bigger-ai/result.json")), 774),
             ("Locked test", run(locked), locked["boards"])]
    (OUT / "results.json").write_text(json.dumps({
        "site": site,
        "fifths": locked["human_fail_rate_from_safest_to_riskiest_fifth"],
        "human_fail_rate": locked["human_fail_rate"],
        "ai_alone": locked["ai_alone_auc_and_95"], "facts_alone": locked["features_auc"],
        "games_per_board": more_games_help(),
        "tries": [{"name": n, "boards": b, "gain": r["gain_and_95"], "alone": r["ai_risk_alone_auc"], "wins": r["ai_win_rate"]}
                  for n, r, b in tries],
        "why": why(load("008-bigger-ai/result.json"), load("009-why-it-misses/result.json")),
    }, indent=1))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    results_file(boards_file(sys.argv[1], int(sys.argv[2])))
