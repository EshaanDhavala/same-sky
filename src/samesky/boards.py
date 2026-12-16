"""Boards: two overlapping views of the same dots, plus loading, splitting and generating them."""
import hashlib
import json
import os
import random
from dataclasses import asdict, dataclass
from pathlib import Path

RAW = Path(__file__).resolve().parents[2] / "data" / "raw" / "onecommon"
CENTER, RADIUS = 215, 200  # OneCommon draws each view as a circle inside a 430px square


@dataclass(frozen=True)
class Dot:
    id: str
    x: int
    y: int
    size: int  # 7 (small) to 13 (large)
    shade: int  # about 53 (dark) to 203 (light)


@dataclass(frozen=True)
class Board:
    id: str
    views: tuple[tuple[Dot, ...], tuple[Dot, ...]]

    @property
    def shared(self) -> set[str]:
        a, b = ({d.id for d in v} for v in self.views)
        return a & b

    def to_json(self) -> dict:
        return {"id": self.id, "views": [[asdict(d) for d in v] for v in self.views]}

    @staticmethod
    def from_json(data: dict) -> "Board":
        return Board(data["id"], tuple(tuple(Dot(**d) for d in v) for v in data["views"]))


@dataclass(frozen=True)
class HumanGame:
    board: Board
    won: bool
    events: tuple[dict, ...]


def _shade(color) -> int:
    return int(color[4:].split(",")[0]) if isinstance(color, str) else int(color)


def _board(scenario: dict) -> Board:
    views = tuple(
        tuple(Dot(str(d["id"]), d["x"], d["y"], d["size"], _shade(d["color"])) for d in view)
        for view in scenario["kbs"]
    )
    return Board(scenario["uuid"], views)


def split_of(board_id: str) -> str:
    """Stable split by board: about 67% train, 11% dev, 22% test. The test boards come in two halves, so a later
    model can still be tested on boards nobody has opened."""
    n = int(hashlib.sha256(f"same-sky-v1:{board_id}".encode()).hexdigest(), 16) % 6760
    if n < 5260:
        return "train" if n < 4500 else "dev"
    return "test-a" if hashlib.sha256(f"same-sky-test-half:{board_id}".encode()).digest()[0] % 2 else "test-b"


def load_human_games(split: str) -> list[HumanGame]:
    if split not in {"train", "dev", "test-a", "test-b"}:
        raise ValueError(split)
    if split.startswith("test") and os.environ.get("SAMESKY_OPEN_TEST") != split:
        raise PermissionError(f"{split} is locked. Each half can be opened once, with the owner's OK. See docs/PLAN.md.")
    games = []
    for t in json.loads((RAW / "final_transcripts.json").read_text()):
        if t["outcome"]["reward"] not in (0, 1) or split_of(t["scenario"]["uuid"]) != split:
            continue
        events = tuple(
            {"player": e["agent"], "action": e["action"], "data": e["data"]} for e in t["events"]
        )
        games.append(HumanGame(_board(t["scenario"]), t["outcome"]["reward"] == 1, events))
    return sorted(games, key=lambda g: hashlib.sha256(g.board.id.encode()).hexdigest())


def generate_board(seed: int, n_shared: int, n_dots: int = 7, min_gap: int = 31) -> Board:
    """Make a new board the way OneCommon does: one big sky, two shifted circular views."""
    rng = random.Random(f"same-sky-board:{seed}:{n_shared}")
    while True:
        angle_x, angle_y = rng.uniform(-1, 1), rng.uniform(-1, 1)
        norm = max((angle_x**2 + angle_y**2) ** 0.5, 1e-6)
        shift = rng.uniform(35, 210)
        sx, sy = round(angle_x / norm * shift), round(angle_y / norm * shift)
        stars: list[tuple[int, int]] = []
        for _ in range(700):
            x, y = rng.randint(-175, 605), rng.randint(-175, 605)
            if all((x - a) ** 2 + (y - b) ** 2 >= min_gap**2 for a, b in stars):
                stars.append((x, y))
        rng.shuffle(stars)

        def inside(x, y):
            return (x - CENTER) ** 2 + (y - CENTER) ** 2 <= RADIUS**2

        both = [s for s in stars if inside(*s) and inside(s[0] - sx, s[1] - sy)]
        only_a = [s for s in stars if inside(*s) and not inside(s[0] - sx, s[1] - sy)]
        only_b = [s for s in stars if not inside(*s) and inside(s[0] - sx, s[1] - sy)]
        extra = n_dots - n_shared
        if min(len(both) - n_shared, len(only_a) - extra, len(only_b) - extra) < 0:
            continue
        look = lambda: (round(rng.uniform(7, 13)), rng.randint(53, 203))
        chosen = [(s, look()) for s in both[:n_shared]]
        a = chosen + [(s, look()) for s in only_a[:extra]]
        b = chosen + [(s, look()) for s in only_b[:extra]]
        ids = {s: str(i) for i, (s, _) in enumerate({**dict(a), **dict(b)}.items())}
        view_a = [Dot(ids[s], s[0], s[1], *l) for s, l in a]
        view_b = [Dot(ids[s], s[0] - sx, s[1] - sy, *l) for s, l in b]
        rng.shuffle(view_a)
        rng.shuffle(view_b)
        return Board(f"gen-{seed}-{n_shared}", (tuple(view_a), tuple(view_b)))
