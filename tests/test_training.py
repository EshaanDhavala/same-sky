import json

from samesky.boards import HumanGame, generate_board
from samesky.training import examples, turns

BOARD = generate_board(2, 4)
PICK = sorted(BOARD.shared)[0]


def ev(player, action, data):
    return {"player": player, "action": action, "data": data}


GAME = HumanGame(BOARD, True, (
    ev(0, "message", "hi"), ev(0, "message", "big black one?"), ev(1, "message", "yes"),
    ev(1, "select", PICK), ev(0, "message", "ok"), ev(0, "select", PICK),
))


def test_turns_join_back_to_back_messages_and_drop_chat_after_a_pick():
    assert turns(GAME) == [(0, "message", "hi\nbig black one?"), (1, "message", "yes"),
                           (1, "select", PICK), (0, "select", PICK)]


def test_examples_never_show_the_answer_or_the_partner_view():
    rows = examples(GAME)
    assert len(rows) == 4
    assert "big black one?" not in rows[0]["messages"][1]["content"]
    assert "Partner: hi" in rows[1]["messages"][1]["content"]
    views = {r["messages"][1]["content"].split("Chat so far")[0] for r in rows}
    assert len(views) == 2
    last = json.loads(rows[3]["messages"][2]["content"])
    assert BOARD.views[0][last["pick"] - 1].id == PICK
    assert "Time is up" in rows[3]["messages"][1]["content"]
