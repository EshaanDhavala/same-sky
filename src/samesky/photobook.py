"""PhotoBook with text: each player has 6 photos, described in words, and decides which of 3 the partner also has."""
import asyncio
import hashlib
import json
import os
import random
import re
import time
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import httpx

RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
MAX_MESSAGES = 14  # people send about 13 a round
NUMBERED = re.compile(r"\[\d\]|#\d|\b(photo|picture|image|number) \d\b", re.I)

RULES = """You are playing a two-player game by text chat.

Each of you has your own set of 6 photos. Some photos are in both sets, the rest are only in one. You cannot see \
your partner's set. Three of your photos are marked DECIDE. For each of those, find out by chatting whether your \
partner's set has that same photo. Your partner has three of their own to decide. You win only if both of you get \
all three right.

Talk the way people chat: short messages, one photo at a time. Ask about your photos as questions, like "do you \
have a man on a red bike?", and when your partner asks you something, answer yes or no first. Many photos \
are only in one set, and some look alike, so check the details before you say yes, and say no if it does not match. \
The bracketed numbers are private and your partner's are different, so never mention them."""

TURN = """Your photos:
{view}

Chat so far:
{chat}

{ask}"""
TALK = """Your turn. In thought, go over your partner's last message: does one of your photos fit every detail? \
Then write message, the one short thing your partner will read. Set done to true only if you already know the answer for all three DECIDE photos."""
MARK = """The chat is over. One of your DECIDE photos is: "{photo}"
In thought, recall what was said about this photo. Then answer: does your partner's set have the same photo?"""
BLOCKED = 'Your last message was not sent because it quoted a photo number: "{said}". Describe the photo instead.\n'
PROMPT_VERSION = hashlib.sha256((RULES + TURN + TALK + MARK + BLOCKED).encode()).hexdigest()[:8]


@dataclass(frozen=True)
class Round:
    id: str
    photos: tuple[tuple[str, ...], tuple[str, ...]]
    decide: tuple[frozenset, frozenset]

    def kind(self, me: int, photo: str) -> str:
        """What a photo this player has to decide really is."""
        if photo not in self.photos[1 - me]:
            return "different"
        return "shared_both_decide" if photo in self.decide[1 - me] else "shared_only_one_decides"

    def to_json(self) -> dict:
        return {"id": self.id, "photos": self.photos, "decide": [sorted(d) for d in self.decide]}

    @staticmethod
    def from_json(data: dict) -> "Round":
        return Round(data["id"], tuple(map(tuple, data["photos"])), tuple(map(frozenset, data["decide"])))


def load_rounds() -> tuple[list[Round], dict]:
    """The distinct rounds, and for each (round, player, photo) the list of human mistakes as True or False."""
    rounds, wrong = {}, defaultdict(list)
    for path in sorted((RAW / "photobook" / "logs").glob("*.json")):
        for r in json.loads(path.read_text())["rounds"]:
            sides = []
            for p in "AB":
                decide = frozenset(i for i, h in zip(r["images"][p], r["highlighted"][p]) if h)
                marks = {}
                for m in r["messages"]:
                    if m["speaker"] == p and m["message"].startswith("<selection>"):
                        _, label, photo = m["message"].split()[:3]
                        marks[photo] = label == "<com>"
                sides.append((tuple(sorted(r["images"][p])), decide, marks))
            sides.sort(key=lambda s: (s[0], sorted(s[1])))  # the same round was played with the sides swapped
            key = json.dumps([[s[0], sorted(s[1])] for s in sides])
            rid = hashlib.sha256(key.encode()).hexdigest()[:12]
            rounds[rid] = Round(rid, (sides[0][0], sides[1][0]), (sides[0][1], sides[1][1]))
            for me, (_, decide, marks) in enumerate(sides):
                for photo in decide:
                    wrong[rid, me, photo].append(marks.get(photo) != (photo in sides[1 - me][0]))
    return [rounds[i] for i in sorted(rounds)], dict(wrong)


def load_captions(per_photo: int = 3) -> dict[int, str]:
    """COCO's human-written captions, by photo number."""
    found = defaultdict(list)
    for a in json.loads((RAW / "coco" / "annotations" / "captions_train2014.json").read_text())["annotations"]:
        found[a["image_id"]].append(" ".join(a["caption"].split()).rstrip(". "))
    return {i: ". ".join(c[:per_photo]) + "." for i, c in found.items()}


def photo_number(photo: str) -> int:
    return int(photo.rsplit("_", 1)[1].split(".")[0])


async def play_round(rnd: Round, captions: dict[int, str], ask, seed: int) -> dict:
    """`ask(system, user, schema)` returns the player's reply as a dict."""
    rng = random.Random(f"{rnd.id}:{seed}")
    order = [rng.sample(p, len(p)) for p in rnd.photos]
    views = ["\n".join(f"[{n}]{' DECIDE' if p in rnd.decide[me] else ''} {captions[photo_number(p)]}"
                       for n, p in enumerate(order[me], 1)) for me in (0, 1)]
    chat, done, me, leaks, blocked = [], [False, False], rng.randrange(2), 0, ""

    def shown(who: int, request: str) -> str:
        lines = "\n".join(f"{'You' if p == who else 'Partner'}: {m}" for p, m in chat)
        return TURN.format(view=views[who], chat=lines or "(nobody has spoken yet)", ask=request)

    talk = {"thought": {"type": "string", "maxLength": 280}, "message": {"type": "string", "minLength": 1, "maxLength": 160, "digits": False},
            "done": {"type": "boolean"}}
    while len(chat) < MAX_MESSAGES and not (all(done) and len(chat) >= 2):
        reply = await ask(RULES, shown(me, blocked + TALK), talk)
        if NUMBERED.search(reply["message"]):
            leaks, blocked = leaks + 1, BLOCKED.format(said=reply["message"])
            if leaks >= 6:
                break
            continue
        chat.append((me, reply["message"].strip()))
        done[me], me, blocked = reply["done"], 1 - me, ""

    marks = {}
    schema = {"thought": {"type": "string", "maxLength": 280},
              "answer": {"type": "string", "enum": ["partner has it", "partner does not have it"]}}
    for who in (0, 1):
        for photo in order[who]:
            if photo in rnd.decide[who]:
                reply = await ask(RULES, shown(who, MARK.format(photo=captions[photo_number(photo)])), schema)
                marks[f"{who}:{photo}"] = reply["answer"] == "partner has it"
    return {"round": rnd.id, "seed": seed, "chat": chat, "done": done, "leaks": leaks, "finished": leaks < 6,
            "marks": marks, "prompt": PROMPT_VERSION}


def reply_regex(fields: dict) -> str:
    """The reply format as a fixed pattern, for vLLM. See players.reply_pattern for why."""
    def value(f):
        if "enum" in f:
            return '"(' + "|".join(f["enum"]) + ')"'
        if f["type"] == "boolean":
            return "(true|false)"
        banned = r'"\\\n\[\]' + ("" if f.get("digits", True) else "0-9")  # no digits means no photo numbers
        return rf'"[^{banned}]{{1,{f["maxLength"]}}}"'
    return r"\{" + ", ".join(f'"{name}": {value(f)}' for name, f in fields.items()) + r"\}"


async def _play_many(rounds, captions, repeats, out: Path, model: str, url: str, parallel: int) -> None:
    done = {(g["round"], g["seed"]) for g in map(json.loads, out.open())} if out.exists() else set()
    todo = [(r, s) for s in range(repeats) for r in rounds if (r.id, s) not in done]
    gate, errors, start, temperature = asyncio.Semaphore(parallel), [], time.time(), 0.8
    async with httpx.AsyncClient(base_url=url, timeout=600) as client:

        async def ask(system, user, fields):
            body = {"model": model, "temperature": temperature, "max_tokens": 400,
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                    "chat_template_kwargs": {"enable_thinking": False}}
            if os.environ.get("SAMESKY_SERVER") == "vllm":
                body["structured_outputs"] = {"regex": reply_regex(fields)}
            else:
                schema = {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}
                body["response_format"] = {"type": "json_schema",
                                           "json_schema": {"name": "turn", "schema": schema, "strict": True}}
            reply = await client.post("/v1/chat/completions", json=body)
            reply.raise_for_status()
            return json.loads(reply.json()["choices"][0]["message"]["content"])

        async def one(rnd, seed, f):
            async with gate:
                try:
                    game = await play_round(rnd, captions, ask, seed)
                except (httpx.HTTPError, ValueError, KeyError) as e:
                    errors.append(f"{type(e).__name__}: {str(e)[:160]}")
                    return
                f.write(json.dumps(game | {"model": model, "temperature": temperature}) + "\n")
                f.flush()

        with out.open("a") as f:
            await asyncio.gather(*(one(r, s, f) for r, s in todo))
    print(f"{len(todo) - len(errors)} rounds, {len(errors)} errors, {time.time() - start:.0f}s", sorted(set(errors))[:3], flush=True)


def play_many(rounds, captions, repeats, out, model, url, parallel=8) -> list[dict]:
    """Play every round `repeats` times, saving as it goes and resuming where it stopped."""
    out.parent.mkdir(parents=True, exist_ok=True)
    asyncio.run(_play_many(rounds, captions, repeats, out, model, url, parallel))
    ids = {r.id for r in rounds}
    return [g for g in map(json.loads, out.open()) if g["round"] in ids and g["seed"] < repeats]
