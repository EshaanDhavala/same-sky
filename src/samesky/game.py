"""One game: two players take turns talking until both have picked."""
import random
import re

from .boards import Board
from .perception import Eyes, describe

MAX_MESSAGES = 16
PRIVATE = re.compile(r"\[\d\]|\bdot \d\b|#\d|[(,]\s*[-+]?\d{1,3}\s*[,)]|[-+]\d{2}")  # dot numbers, coordinates


async def play(board: Board, players, eyes: Eyes, seed: int, max_messages: int = MAX_MESSAGES) -> dict:
    rng = random.Random(f"{board.id}:{seed}")
    views = [describe(v, eyes, rng) for v in board.views]
    chat: list[tuple[int, str]] = []
    picks: list[str | None] = [None, None]
    events, bad, leaks, blocked = [], 0, 0, ""
    me, talked = rng.randrange(2), 0
    while None in picks:
        if picks[me] is not None:
            me = 1 - me
        # Once your partner has picked, they can no longer read or reply.
        must_pick = talked >= max_messages or picks[1 - me] is not None
        act = await players[me].act(views[me], chat, me, must_pick, blocked)
        pick, message = act["pick"], act["message"].strip()
        # In 6,732 of 6,759 human games both people spoke before anyone picked.
        can_pick = must_pick or len({p for p, _ in chat}) == 2
        if must_pick:
            message = ""  # out of messages, or nobody is left to read it
        if PRIVATE.search(message):
            leaks, blocked = leaks + 1, message
            if leaks >= 6:
                break
            continue
        if message:
            chat.append((me, message))
            events.append({"player": me, "action": "message", "data": message, "thought": act.get("thought", "")})
            talked += 1
        if pick and can_pick:  # people usually say which one they are picking as they pick it
            picks[me] = board.views[me][pick - 1].id
            events.append({"player": me, "action": "select", "data": picks[me], "thought": act.get("thought", "")})
            chat.append((me, "(picked a dot)"))
        elif not message:
            bad += 1
            if bad >= 4:
                break
            continue
        me, blocked = 1 - me, ""
    return {
        "board": board.id,
        "seed": seed,
        "won": None not in picks and picks[0] == picks[1],
        "finished": None not in picks,
        "picks": picks,
        "events": events,
        "messages": talked,
        "bad_turns": bad,
        "blocked_leaks": leaks,
    }
