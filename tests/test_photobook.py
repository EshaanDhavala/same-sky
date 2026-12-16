import asyncio
import json
import re

from samesky.photobook import MARK, RULES, TALK, Round, play_round, reply_regex

PHOTOS = [f"x/COCO_train2014_{i:012d}.jpg" for i in range(8)]
ROUND = Round("r", (tuple(PHOTOS[:6]), tuple(PHOTOS[2:])), (frozenset(PHOTOS[:3]), frozenset(PHOTOS[3:6])))
CAPTIONS = {i: f"caption {i}" for i in range(8)}


def play(message):
    seen = []

    async def ask(system, user, schema):
        seen.append(user)
        if "message" in schema:
            return {"thought": "", "message": message, "done": True}
        return {"thought": "", "answer": "partner has it"}

    return asyncio.run(play_round(ROUND, CAPTIONS, ask, 0)), seen


def test_photo_kinds():
    assert ROUND.kind(0, PHOTOS[0]) == "different"
    assert ROUND.kind(0, PHOTOS[2]) == "shared_only_one_decides"
    both = Round("r", ROUND.photos, (frozenset(PHOTOS[2:5]), frozenset(PHOTOS[2:5])))
    assert both.kind(1, PHOTOS[3]) == "shared_both_decide"


def test_each_player_sees_and_marks_only_their_own_three():
    game, seen = play("a dog on a bed")
    assert game["finished"] and len(game["chat"]) == 2
    assert {k for k in game["marks"]} == {f"0:{p}" for p in PHOTOS[:3]} | {f"1:{p}" for p in PHOTOS[3:6]}
    for text in seen:
        assert text.count("DECIDE ") >= 3 and text.split("Chat so far")[0].count("caption") == 6
        assert not ("caption 0" in text and "caption 7" in text)


def test_quoting_photo_numbers_is_blocked():
    game, _ = play("do you have photo 3?")
    assert not game["finished"] and game["chat"] == []


def test_round_survives_the_trip_to_kaggle():
    assert Round.from_json(json.loads(json.dumps(ROUND.to_json()))) == ROUND


def test_fixed_pattern_accepts_only_valid_replies():
    fields = {"message": {"type": "string", "maxLength": 20}, "done": {"type": "boolean"}, "photo_1": {"enum": ["a", "b c"]}}
    good = {"message": "a dog, it's big", "done": True, "photo_1": "b c"}
    assert re.fullmatch(reply_regex(fields), json.dumps(good))
    assert not re.fullmatch(reply_regex(fields), json.dumps(good | {"photo_1": "c"}))
    assert not re.fullmatch(reply_regex(fields), json.dumps(good | {"message": ""}))
    fields["message"]["digits"] = False
    assert re.fullmatch(reply_regex(fields), json.dumps(good))
    assert not re.fullmatch(reply_regex(fields), json.dumps(good | {"message": "photo 3"}))


def test_instructions_do_not_give_the_trap_away():
    """People were never told that a photo their partner must judge can sit unmarked in their own set."""
    for hint in ("marked or not", "unmarked", "all 6", "all six"):
        assert hint not in RULES + TALK + MARK
