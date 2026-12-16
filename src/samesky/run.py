"""Play many games at once, save every transcript, and resume where it left off."""
import asyncio
import json
import os
import time
from dataclasses import asdict
from pathlib import Path

import anthropic
import httpx

from .budget import Budget, OverBudget
from .game import play
from .players import PROMPT_VERSION, ClaudePlayer, LocalPlayer, Setup, TunedPlayer

RUNS = Path(os.environ.get("SAMESKY_RUNS") or Path(__file__).resolve().parents[2] / "data" / "runs")


LOCAL_URL = os.environ.get("SAMESKY_LOCAL_URL", "http://127.0.0.1:8099")


def _client(setup: Setup):
    if setup.model.startswith("claude-"):
        return anthropic.AsyncAnthropic(max_retries=6)
    return httpx.AsyncClient(base_url=LOCAL_URL, timeout=600)


async def _run(setup: Setup, boards, seeds: range, budget: Budget, out: Path, parallel: int):
    done = set()
    if out.exists():
        saved = [json.loads(line) for line in out.open()]
        if any(g.get("prompt") != PROMPT_VERSION or g["setup"] != asdict(setup) for g in saved):
            raise ValueError(f"{out} was made with a different prompt or setup. Use a new tag or name.")
        done = {(g["board"], g["seed"]) for g in saved}
    todo = [(b, s) for s in seeds for b in boards if (b.id, s) not in done]
    gate, errors, over = asyncio.Semaphore(parallel), [], False
    async with _client(setup) as client:
        with out.open("a") as f:

            async def one(board, seed):
                nonlocal over
                async with gate:
                    if over:
                        return
                    try:
                        if setup.model.startswith("claude-"):
                            player = ClaudePlayer(client, budget, setup)
                        else:
                            player = (TunedPlayer if setup.tuned else LocalPlayer)(client, setup)
                        game = await play(board, (player, player), setup.eyes, seed)
                    except OverBudget:
                        over = True
                        return
                    except (anthropic.AuthenticationError, anthropic.PermissionDeniedError):
                        raise
                    except (anthropic.APIError, httpx.HTTPError, RuntimeError, ValueError) as e:
                        errors.append(f"{type(e).__name__}: {str(e)[:160]}")
                        return
                    f.write(json.dumps(game | {"setup": asdict(setup), "prompt": PROMPT_VERSION}) + "\n")
                    f.flush()

            await asyncio.gather(*(one(b, s) for b, s in todo))
    return errors, over


def run(setup: Setup, boards, repeats: int, cap: float, tag: str, parallel: int = 24, first: int = 0) -> list[dict]:
    """Returns the saved games for these boards. `cap` is dollars for this call. Game numbers start at `first`, so
    a long run can be split over two sessions without playing the same game twice."""
    seeds = range(first, first + repeats)
    folder = RUNS / tag
    folder.mkdir(parents=True, exist_ok=True)
    out, budget, start = folder / f"{setup.name}.jsonl", Budget(cap), time.time()
    errors, over = asyncio.run(_run(setup, boards, seeds, budget, out, parallel))
    with (folder / "spend.jsonl").open("a") as f:
        f.write(json.dumps({"setup": setup.name, "dollars": budget.spent, "calls": budget.calls}) + "\n")
    ids = {b.id for b in boards}
    games = [g for g in map(json.loads, out.open()) if g["board"] in ids and g["seed"] in seeds]
    note = " STOPPED AT CAP" if over else ""
    print(f"{setup.name}: {len(games)} games, ${budget.spent:.4f}, {time.time() - start:.0f}s, "
          f"{len(errors)} errors{note}")
    for e in sorted(set(errors))[:3]:
        print("  ", e)
    return games
