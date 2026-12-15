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
model = str(next(Path("/kaggle/input").rglob("merged/config.json")).parent) if trained else job["hf_model"]
thinks = [] if trained else ["--reasoning-parser", "qwen3"]

servers = []
for gpu in range(2):
    log = open(WORK / f"server{gpu}.log", "w")
    servers.append(subprocess.Popen(
        [sys.executable, "-m", "vllm.entrypoints.openai.api_server", "--model", model,
         "--served-model-name", job["model"], "--port", str(8100 + gpu), "--dtype", "half",
         "--max-model-len", "8192", "--gpu-memory-utilization", "0.9", "--max-num-seqs", "48",
         "--enable-prefix-caching", *thinks,
         # Without this, small models sometimes fill the whole reply with blank space.
         "--structured-outputs-config", '{"backend": "xgrammar", "disable_any_whitespace": true}', *job.get("server_args", [])],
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
for s in job["setups"]:
    s = dict(s, eyes=Eyes(**s.get("eyes", {})))
    run(Setup(model=job["model"], **s), boards, job["repeats"], cap=0, tag=job["tag"], parallel=40)
"""


def work(half):
    env = os.environ | {"PYTHONPATH": str(INPUT), "SAMESKY_RUNS": str(WORK / f"half{half}"),
                        "SAMESKY_LOCAL_URL": f"http://127.0.0.1:{8100 + half}"}
    subprocess.run([sys.executable, "-c", WORKER, str(INPUT / "job.json"), str(half)], env=env, check=False)


threads = [threading.Thread(target=work, args=(h,)) for h in range(2)]
[t.start() for t in threads]
[t.join() for t in threads]
for s in servers:
    s.terminate()
print(f"done after {time.time() - start:.0f}s")
