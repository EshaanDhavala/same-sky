"""Turn human games into training chats: what one person saw, what their partner said, what they said and picked."""
import json
import random
from pathlib import Path

from .boards import HumanGame, load_human_games
from .perception import Eyes, describe
from .players import dialogue, write_act

OUT = Path(__file__).resolve().parents[2] / "data" / "training"


def acts(game: HumanGame) -> list[tuple[int, str, int]]:
    """Human play as (player, message, pick) turns, the same shape our game uses. Back-to-back messages are
    joined, and chat after the first pick is dropped, because our game ends there."""
    out: list[tuple[int, str, int]] = []
    for e in game.events:
        me, (last, said, picked) = e["player"], out[-1] if out else (None, "", 0)
        if e["action"] == "select":
            pick = next(i for i, d in enumerate(game.board.views[me], 1) if d.id == e["data"])
            if last == me and not picked:
                out[-1] = (me, said, pick)
            else:
                out.append((me, "", pick))
        elif any(p for _, _, p in out):
            continue
        elif last == me:
            out[-1] = (me, said + "\n" + e["data"].strip(), 0)
        else:
            out.append((me, e["data"].strip(), 0))
    return out


def examples(game: HumanGame, eyes: Eyes = Eyes()) -> list[dict]:
    """One chat per person, ending with their pick."""
    rng = random.Random(f"train:{game.board.id}")
    views, rows = [describe(v, eyes, rng) for v in game.board.views], []
    for me in (0, 1):
        chat: list[tuple[int, str]] = []
        for who, message, pick in acts(game):
            if who == me and pick:
                chat.append((me, write_act(message, pick)))
                break
            if message:
                chat.append((who, message))
            if pick:
                chat.append((who, "(picked a dot)"))
        rows.append({"messages": dialogue(views[me], chat, me)})
    return rows


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    games = load_human_games("train")
    held = len(games) // 20  # a slice of train, only for watching the training loss
    for name, part in (("valid", games[:held]), ("train", games[held:])):
        rows = [r for g in part for r in examples(g)]
        (OUT / f"{name}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
        lost = sum(not g.won for g in part) / len(part)
        print(f"{name}: {len(part)} games ({lost:.0%} lost), {len(rows)} chats")


if __name__ == "__main__":
    main()
