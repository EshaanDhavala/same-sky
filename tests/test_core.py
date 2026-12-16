import asyncio
import json
import random
import re

import numpy as np
import pytest

from samesky.boards import CENTER, RADIUS, Board, Dot, generate_board, load_human_games, split_of
from samesky.compare import loss_types
from samesky.budget import Budget, OverBudget
from samesky.game import play
from samesky.perception import Eyes, describe
from samesky.players import Setup, prompt, read_reply, reply_pattern, reply_schema
from samesky.score import add_ai, adds_signal, auc, features, paired_gain


class Script:
    """A player that follows a fixed list of actions and records what it was shown."""

    def __init__(self, *acts):
        self.acts, self.seen = list(acts), []

    async def act(self, view, chat, me, must_pick, blocked=""):
        self.seen.append((view, list(chat), must_pick, blocked))
        return self.acts.pop(0)


def say(m):
    return {"message": m, "pick": 0}


def pick(n):
    return {"message": "", "pick": n}


BOARD = generate_board(1, 5)


def go(a, b, **kw):
    return asyncio.run(play(BOARD, (a, b), Eyes(), 0, **kw))


def slot(player, dot):
    return next(i for i, d in enumerate(BOARD.views[player], 1) if d.id == dot)


def test_same_dot_wins_and_different_dot_loses():
    x, y = sorted(BOARD.shared)[:2]
    win = go(Script(say("a"), pick(slot(0, x))), Script(say("b"), pick(slot(1, x))))
    lose = go(Script(say("a"), pick(slot(0, x))), Script(say("b"), pick(slot(1, y))))
    assert win["won"] and win["picks"] == [x, x]
    assert lose["finished"] and not lose["won"]


def test_nobody_can_pick_before_anyone_talks():
    x = sorted(BOARD.shared)[0]
    early = lambda p: Script(pick(1), pick(1), pick(1), pick(1), pick(slot(p, x)))
    game = go(early(0), early(1))
    assert not game["finished"] and not game["won"]


def test_partner_must_pick_after_the_other_has_picked():
    x = sorted(BOARD.shared)[0]
    a = Script(say("a"), pick(slot(0, x)), pick(slot(0, x)))
    b = Script(say("b"), pick(slot(1, x)), pick(slot(1, x)))
    go(a, b)
    assert [s[2] for s in a.seen + b.seen].count(True) == 1


def test_a_player_can_say_which_dot_while_picking_it():
    x = sorted(BOARD.shared)[0]
    both = [say("a"), {"message": "the big one, ok", "pick": slot(0, x)}], [say("b"), pick(slot(1, x))]
    a, b = (Script(*acts, pick(slot(p, x))) for p, acts in enumerate(both))
    game = go(a, b)
    said = [e["data"] for e in game["events"] if e["action"] == "message"]
    assert game["won"] and (said == ["b", "a"] or said[-1] == "the big one, ok")


def test_message_limit_forces_a_pick():
    x = sorted(BOARD.shared)[0]
    a, b = (Script(say("hi"), say("hi"), pick(slot(p, x))) for p in (0, 1))
    game = go(a, b, max_messages=4)
    assert game["messages"] == 4 and game["won"]


def test_players_never_see_the_partner_view_or_dot_ids():
    x = sorted(BOARD.shared)[0]
    a, b = Script(say("a"), pick(slot(0, x))), Script(say("b"), pick(slot(1, x)))
    go(a, b)
    assert a.seen[0][0] != b.seen[0][0]
    system, user = prompt(Setup("t"), a.seen[0][0], [(0, "hi")], 1, False)
    assert b.seen[0][0] not in system + user and "Partner: hi" in user


def test_description_hides_exact_size_and_shade():
    text = describe((Dot("1", CENTER, CENTER - RADIUS, 13, 187),), Eyes(), random.Random(0))
    assert text == "[1] very large, light gray, at (+0, +100)"


def test_blurry_eyes_can_make_one_dot_look_different_to_each_player():
    dot, rng = (Dot("1", 200, 200, 10, 115),), random.Random(0)
    assert len({describe(dot, Eyes(size_noise=1.5, shade_noise=25), rng) for _ in range(30)}) > 1


@pytest.mark.parametrize("n", [4, 5, 6])
def test_generated_boards_are_valid(n):
    for seed in range(15):
        b = generate_board(seed, n)
        assert b == generate_board(seed, n) and len(b.shared) == n
        va, vb = ({d.id: d for d in v} for v in b.views)
        assert len(va) == len(vb) == 7
        assert len({(va[i].x - vb[i].x, va[i].y - vb[i].y) for i in b.shared}) == 1
        assert all((va[i].size, va[i].shade) == (vb[i].size, vb[i].shade) for i in b.shared)
        for v in b.views:
            assert all((d.x - CENTER) ** 2 + (d.y - CENTER) ** 2 <= RADIUS**2 for d in v)


def test_budget_stops_spending():
    b = Budget(0.001)
    b.check()
    b.add("claude-haiku-5-5", 10_000, 0)
    assert b.spent == pytest.approx(0.001)
    with pytest.raises(OverBudget):
        b.check()


def test_test_split_is_locked(monkeypatch):
    monkeypatch.delenv("SAMESKY_OPEN_TEST", raising=False)
    for half, other in (("test-a", "test-b"), ("test-b", "test-a")):
        monkeypatch.delenv("SAMESKY_OPEN_TEST", raising=False)
        with pytest.raises(PermissionError):
            load_human_games(half)
        monkeypatch.setenv("SAMESKY_OPEN_TEST", other)  # opening one half must not open the other
        with pytest.raises(PermissionError):
            load_human_games(half)
    with pytest.raises(ValueError):
        load_human_games("test")
    assert split_of("S_abc") == split_of("S_abc")


def test_scoring():
    failed = np.array([0, 0, 1, 1] * 20)
    assert auc(failed, failed) == 1.0
    gain, low, high = paired_gain(failed, failed, np.tile([0, 1, 0, 1], 20), reps=200)
    assert gain == pytest.approx(0.5) and low > 0.3 and high < 0.7
    assert np.isfinite(features(BOARD)).all()


def test_a_useful_ai_signal_helps_and_noise_does_not():
    rng = np.random.default_rng(0)
    failed = rng.integers(0, 2, 400)
    base = np.full(400, 0.3) + rng.normal(0, 0.05, 400)
    assert auc(failed, add_ai(base, failed + rng.normal(0, 1, 400), failed)) > 0.7
    assert auc(failed, add_ai(base, rng.normal(0, 1, 400), failed)) < 0.58
    assert adds_signal(base, failed + rng.normal(0, 1, 400), failed) < 0.001
    assert adds_signal(base, rng.normal(0, 1, 400), failed) > 0.01


@pytest.mark.parametrize("leak", ["mine is [3]", "look at dot 4", "it is #2", "it is at (+20, -35)", "x is +45"])
def test_private_notes_never_reach_the_partner(leak):
    x = sorted(BOARD.shared)[0]
    a, b = (Script(say(leak), say("hi"), pick(slot(p, x))) for p in (0, 1))
    game = go(a, b)
    assert a.seen[1][3] == leak or b.seen[1][3] == leak
    assert not any(s[3] for s in a.seen[2:] + b.seen[2:])
    assert game["blocked_leaks"] == 2 and leak not in [e["data"] for e in game["events"]]


def test_ordinary_numbers_are_allowed():
    x = sorted(BOARD.shared)[0]
    a, b = (Script(say("3 dots in a row, 1 is black"), pick(slot(p, x))) for p in (0, 1))
    assert go(a, b)["blocked_leaks"] == 0


def test_reply_format_only_offers_legal_moves():
    legal = lambda chat, must: reply_schema(chat, must)["properties"]["move"]["enum"]
    assert legal([(0, "hi")], False) == ["talk"]
    assert legal([(0, "hi"), (1, "yo")], False) == ["talk", "pick"]
    assert legal([(0, "hi"), (1, "yo")], True) == ["pick"]


def test_the_move_decides_even_if_both_fields_are_filled():
    assert read_reply('{"move": "talk", "message": "no, try another", "pick": 4}')["pick"] == 0
    assert read_reply('{"move": "pick", "message": "ok", "pick": 4}') == {"move": "pick", "message": "ok", "pick": 4}


def test_the_fixed_pattern_accepts_only_readable_legal_replies():
    chat = [(0, "hi"), (1, "yo")]
    good = '{"thought": "we agree", "move": "pick", "message": "ok, the big one", "pick": 4}'
    assert re.fullmatch(reply_pattern(chat, False), good) and read_reply(good)["pick"] == 4
    assert not re.fullmatch(reply_pattern([(0, "hi")], False), good)
    assert not re.fullmatch(reply_pattern(chat, False), good.replace("we agree", 'we "agree'))


def test_boards_survive_saving():
    assert Board.from_json(json.loads(json.dumps(BOARD.to_json()))) == BOARD


def test_losses_are_sorted_by_how_many_picks_were_shared():
    shared = frozenset("ab")
    kinds = loss_types([(shared, ["a", "b"]), (shared, ["a", "x"]), (shared, ["x", "y"]), (shared, ["b", "y"])])
    assert kinds == {"both_shared_but_different": 0.25, "one_pick_not_shared": 0.5, "neither_pick_shared": 0.25}


def test_a_run_split_in_two_never_repeats_a_game(monkeypatch, tmp_path):
    import samesky.run as runner

    async def fake_play(board, players, eyes, seed):
        return {"board": board.id, "seed": seed, "won": True, "finished": True}

    monkeypatch.setattr(runner, "play", fake_play)
    monkeypatch.setattr(runner, "RUNS", tmp_path)
    boards, setup = [generate_board(s, 5) for s in range(2)], Setup("x", model="local", tuned=True)
    one = runner.run(setup, boards, 3, cap=0, tag="a")
    two = runner.run(setup, boards, 3, cap=0, tag="b", first=3)
    assert sorted({g["seed"] for g in one}) == [0, 1, 2] and sorted({g["seed"] for g in two}) == [3, 4, 5]
