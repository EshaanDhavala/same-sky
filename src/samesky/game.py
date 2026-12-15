"""One game: two players take turns talking until both have picked."""
import random
import re

from .boards import Board
from .perception import Eyes, describe

MAX_MESSAGES = 16


async def play(board: Board, players, eyes: Eyes, seed: int, max_messages: int = MAX_MESSAGES) -> dict:
    rng = random.Random(f"{board.id}:{seed}")
    views = [describe(v, eyes, rng) for v in board.views]
    chat: list[tuple[int, str]] = []
    picks: list[str | None] = [None, None]
    events, bad = [], 0
    me, talked = rng.randrange(2), 0
    while None in picks:
        if picks[me] is not None:
            me = 1 - me
        # Once your partner has picked, they can no longer read or reply.
        must_pick = talked >= max_messages or picks[1 - me] is not None
        act = await players[me].act(views[me], chat, me, must_pick)
        pick, message = act["pick"], act["message"].strip()
        if pick and (talked >= 1 or must_pick):
            picks[me] = board.views[me][pick - 1].id
            events.append({"player": me, "action": "select", "data": picks[me]})
            chat.append((me, "(picked a dot)"))
        elif message and not must_pick:
            chat.append((me, message))
            events.append({"player": me, "action": "message", "data": message})
            talked += 1
        else:
            bad += 1
            if bad >= 4:
                break
            continue
        me = 1 - me
    said = [e["data"] for e in events if e["action"] == "message"]
    return {
        "board": board.id,
        "seed": seed,
        "won": None not in picks and picks[0] == picks[1],
        "finished": None not in picks,
        "picks": picks,
        "events": events,
        "messages": talked,
        "bad_turns": bad,
        "leaked_numbers": sum(bool(re.search(r"\[\d\]|[-+]\d{2}|\(\s*[-+]?\d+\s*,", m)) for m in said),
    }
