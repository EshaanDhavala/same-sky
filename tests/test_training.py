from samesky.boards import HumanGame, generate_board
from samesky.players import dialogue, read_act, write_act
from samesky.training import acts, examples

BOARD = generate_board(2, 4)
PICK = sorted(BOARD.shared)[0]
SLOT = [next(i for i, d in enumerate(v, 1) if d.id == PICK) for v in BOARD.views]


def ev(player, action, data):
    return {"player": player, "action": action, "data": data}


GAME = HumanGame(BOARD, True, (
    ev(0, "message", "hi"), ev(0, "message", "big black one?"), ev(1, "message", "yes"),
    ev(1, "select", PICK), ev(0, "message", "ok"), ev(0, "select", PICK),
))


def test_turns_join_messages_and_drop_chat_after_a_pick():
    assert acts(GAME) == [(0, "hi\nbig black one?", 0), (1, "yes", SLOT[1]), (0, "", SLOT[0])]


def test_each_person_gets_their_own_view_and_ends_by_picking():
    first, second = (r["messages"] for r in examples(GAME))
    assert first[1]["content"] != second[1]["content"]
    assert [m["content"] for m in first[2:]] == ["hi\nbig black one?", "yes\n(picked a dot)", f"pick {SLOT[0]}"]
    assert second[1]["content"].endswith("hi\nbig black one?")
    assert second[2]["content"] == f"yes\npick {SLOT[1]}"


def test_training_chats_match_what_the_player_sees_in_a_game():
    view = examples(GAME)[0]["messages"][1]["content"].split("You see:\n")[1].split("\n\nChat:")[0]
    live = dialogue(view, [(0, "hi\nbig black one?"), (1, "yes"), (1, "(picked a dot)")], 0)
    assert live == examples(GAME)[0]["messages"][:-1]


def test_acts_survive_writing_and_reading():
    for message, pick in (("yes", 3), ("", 7), ("two\nlines", 0)):
        assert read_act(write_act(message, pick)) == {"message": message, "pick": pick}
