"""Turn human games into fine-tuning examples: what this person saw, then what they said or picked."""
import json
import random
from pathlib import Path

from .boards import HumanGame, load_human_games
from .perception import Eyes, describe
from .players import Setup, prompt

OUT = Path(__file__).resolve().parents[2] / "data" / "training"


def turns(game: HumanGame) -> list[tuple[int, str, str]]:
    """Human chat as alternating turns. Back-to-back messages are joined. Chat after the first pick is dropped,
    because our game ends there."""
    out: list[tuple[int, str, str]] = []
    for e in game.events:
        if e["action"] == "select":
            out.append((e["player"], "select", e["data"]))
        elif any(kind == "select" for _, kind, _ in out):
            continue
        elif out and out[-1][0] == e["player"]:
            out[-1] = (e["player"], "message", out[-1][2].rstrip() + "\n" + e["data"].strip())
        else:
            out.append((e["player"], "message", e["data"].strip()))
    return out


def examples(game: HumanGame, eyes: Eyes = Eyes()) -> list[dict]:
    rng = random.Random(f"train:{game.board.id}")
    views = [describe(v, eyes, rng) for v in game.board.views]
    setup, chat, rows, picked = Setup("human"), [], [], False
    for me, kind, data in turns(game):
        system, user = prompt(setup, views[me], chat, me, must_pick=picked)
        if kind == "select":
            number = next(i for i, d in enumerate(game.board.views[me], 1) if d.id == data)
            reply = {"move": "pick", "message": "", "pick": number}
            chat.append((me, "(picked a dot)"))
            picked = True
        else:
            reply = {"move": "talk", "message": data, "pick": 0}
            chat.append((me, data))
        rows.append({"messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
            {"role": "assistant", "content": json.dumps(reply, ensure_ascii=False)},
        ]})
    return rows


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    games = load_human_games("train")
    held = len(games) // 20  # a slice of train, only for watching the training loss
    for name, part in (("valid", games[:held]), ("train", games[held:])):
        rows = [r for g in part for r in examples(g)]
        (OUT / f"{name}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
        lost = sum(not g.won for g in part) / len(part)
        print(f"{name}: {len(part)} games ({lost:.0%} lost), {len(rows)} examples")


if __name__ == "__main__":
    main()
