"""Runs on Kaggle's two free T4 GPUs: start a model on each, play the games listed in job.json, save transcripts."""
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

INPUT = next(Path("/kaggle/input").rglob("job.json")).parent
WORK = Path("/kaggle/working")
job = json.loads((INPUT / "job.json").read_text())
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "vllm", "anthropic>=2", "httpx"], check=True)

trained = job.get("trained")  # a model made by cloud/train.py, attached as this script's input
name, extra = job["model"], []
if trained and job["hf_model"]:  # a big one: what it learned is a small add-on to a compressed public model
    adapter = next(Path("/kaggle/input").rglob("adapter/adapter_config.json")).parent
    model, name = job["hf_model"], "base"
    extra = ["--enable-lora", "--max-lora-rank", "32", "--lora-modules", f"{job['model']}={adapter}",
             "--chat-template", str(adapter / "chat_template.jinja")]
else:
    model = str(next(Path("/kaggle/input").rglob("merged/config.json")).parent) if trained else job["hf_model"]
thinks = [] if trained else ["--reasoning-parser", "qwen3"]

servers = []
for gpu in range(2):
    log = open(WORK / f"server{gpu}.log", "w")
    servers.append(subprocess.Popen(
        [sys.executable, "-m", "vllm.entrypoints.openai.api_server", "--model", model,
         "--served-model-name", name, "--port", str(8100 + gpu), "--dtype", "half",
         "--max-model-len", "8192", "--gpu-memory-utilization", "0.9", "--max-num-seqs", "48",
         "--enable-prefix-caching", *thinks, *extra,
         *job.get("server_args", [])],
        env=os.environ | {"CUDA_VISIBLE_DEVICES": str(gpu)}, stdout=log, stderr=subprocess.STDOUT))

start = time.time()
for gpu, server in enumerate(servers):
    while True:
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{8100 + gpu}/health", timeout=5)
            break
        except OSError:
            if server.poll() is not None or time.time() - start > 1500:
                print((WORK / f"server{gpu}.log").read_text()[-6000:])
                sys.exit("model server did not start")
            time.sleep(5)
print(f"servers ready after {time.time() - start:.0f}s", flush=True)

# One worker per GPU, each with half the boards.
WORKER = """
import json, sys
from samesky.boards import Board
from samesky.perception import Eyes
from samesky.players import Setup
from samesky.run import run
job, half = json.load(open(sys.argv[1])), int(sys.argv[2])
boards = [Board.from_json(b) for b in job["boards"]][half::2]
setups = [dict(s, eyes=Eyes(**s.get("eyes", {}))) for s in job["setups"]]
first = job.get("first_seed", 0)
# Play a few games first, and stop before wasting hours if they look broken.
for s in setups:
    games = run(Setup(model=job["model"], **s), boards[:20], 1, cap=0, tag=job["tag"], parallel=20, first=first)
    done = [g for g in games if g["finished"]]
    wins, talk = sum(g["won"] for g in done), sum(g["messages"] for g in done) / max(1, len(done))
    print(f"test batch: {len(done)} of {len(boards[:20])} finished, {wins} won, {talk:.1f} messages each", flush=True)
    if len(done) < 0.7 * len(boards[:20]) or wins < 0.15 * len(done) or talk > 12:
        sys.exit(f"{s['name']} looks broken, stopping")
for s in setups:
    run(Setup(model=job["model"], **s), boards, job["repeats"], cap=0, tag=job["tag"], parallel=40, first=first)
"""

# The PhotoBook side test (experiment 004): same idea, different game.
PHOTOBOOK = """
import json, os, sys
from pathlib import Path
from samesky.photobook import Round, play_many
job, half = json.load(open(sys.argv[1])), int(sys.argv[2])
rounds = [Round.from_json(r) for r in job["rounds"]][half::2]
captions = {int(i): c for i, c in job["captions"].items()}
out = Path(os.environ["SAMESKY_RUNS"], job["tag"], job["tag"] + ".jsonl")
for part, repeats in ((rounds[:20], 1), (rounds, job["repeats"])):
    games = play_many(part, captions, repeats, out, job["model"], os.environ["SAMESKY_LOCAL_URL"], 40)
    done = sum(g["finished"] for g in games)
    print(f"{done} of {len(part) * repeats} finished", flush=True)
    if done < 0.7 * len(part) * repeats:
        sys.exit("looks broken, stopping")
"""


def work(half):
    env = os.environ | {"SAMESKY_SERVER": "vllm", "PYTHONPATH": str(INPUT), "SAMESKY_RUNS": str(WORK / f"half{half}"),
                        "SAMESKY_LOCAL_URL": f"http://127.0.0.1:{8100 + half}"}
    try:
        worker = PHOTOBOOK if "rounds" in job else WORKER
        subprocess.run([sys.executable, "-c", worker, str(INPUT / "job.json"), str(half)], env=env, check=False,
                       timeout=60 * job.get("max_minutes", 90))
    except subprocess.TimeoutExpired:
        print("time limit reached, keeping the games played so far", flush=True)


threads = [threading.Thread(target=work, args=(h,)) for h in range(2)]
[t.start() for t in threads]
[t.join() for t in threads]
for s in servers:
    s.terminate()
print(f"done after {time.time() - start:.0f}s")
