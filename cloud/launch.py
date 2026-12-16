"""Send work to Kaggle's free GPUs and bring the results back. Every upload is private.

    python cloud/launch.py push JOB.json     play games: JOB.json names the model, setups, boards and repeats
    python cloud/launch.py train JOB.json    fine-tune on human games: JOB.json names the model and settings
    python cloud/launch.py status
    python cloud/launch.py pull TAG [SLOT]   bring games back into data/runs/TAG
    (Put "slot": "-2" in a games job to run it next to another one. A training job's "slot" keeps its model apart from
    earlier ones, and a games job plays that model with the same "trained_slot".)
    python cloud/launch.py pull-train TAG [SLOT]    bring the training log and adapter back into data/models/TAG
"""
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KAGGLE = str(Path(sys.executable).parent / "kaggle")
GAMES, TRAIN = ("same-sky-job", "same-sky-games"), ("same-sky-train-job", "same-sky-train")
START_TRAINING = """
import subprocess, sys
from pathlib import Path
trainer = next(Path("/kaggle/input").rglob("train.py"))
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "transformers", "peft", "accelerate", "bitsandbytes"], check=True)
sys.exit(subprocess.run([sys.executable, "-m", "torch.distributed.run", "--nproc_per_node=2", str(trainer)]).returncode)
"""


def kaggle(*args, check=True) -> str:
    done = subprocess.run([KAGGLE, *args], capture_output=True, text=True)
    if check and done.returncode:
        sys.exit(done.stdout + done.stderr)
    return done.stdout + done.stderr


def user() -> str:
    lines = kaggle("config", "view").splitlines()
    return next(line.split(":", 1)[1].strip() for line in lines if "username" in line)


def send(names: tuple[str, str], job: dict, fill, code: str, kernel_sources=()) -> None:
    """Upload a private dataset, wait until Kaggle has it, then start a private script that reads it."""
    dataset, kernel_name = names
    me = user()
    with tempfile.TemporaryDirectory() as tmp:
        data, kernel = Path(tmp, "data"), Path(tmp, "kernel")
        data.mkdir()
        kernel.mkdir()
        fill(data)
        (data / "job.json").write_text(json.dumps(job))
        (data / "dataset-metadata.json").write_text(json.dumps(
            {"title": dataset, "id": f"{me}/{dataset}", "licenses": [{"name": "other"}]}))
        state = kaggle("datasets", "status", f"{me}/{dataset}", check=False)
        if "ready" in state:
            print(kaggle("datasets", "version", "-p", str(data), "-m", job["tag"], "--dir-mode", "zip"))
        else:
            print(kaggle("datasets", "create", "-p", str(data), "--dir-mode", "zip"))
        (kernel / "main.py").write_text(code)
        (kernel / "kernel-metadata.json").write_text(json.dumps({
            "id": f"{me}/{kernel_name}", "title": kernel_name, "code_file": "main.py",
            "language": "python", "kernel_type": "script", "is_private": True, "enable_gpu": True,
            "enable_internet": True, "dataset_sources": [f"{me}/{dataset}"],
            "competition_sources": [], "kernel_sources": [f"{me}/{k}" for k in kernel_sources]}))
        time.sleep(20)
        for _ in range(60):  # the script must not start before the upload is ready
            if "ready" in kaggle("datasets", "status", f"{me}/{dataset}", check=False):
                break
            time.sleep(5)
        limit = ["--timeout", str(60 * job["stop_after_minutes"])] if "stop_after_minutes" in job else []
        print(kaggle("kernels", "push", "-p", str(kernel), "--accelerator", "NvidiaTeslaT4", *limit))


def push(job_path: str) -> None:
    from samesky.boards import generate_board, load_human_games

    job = json.loads(Path(job_path).read_text())
    if "photobook" in job:  # rounds and photo descriptions only, never how people answered
        from samesky.photobook import load_captions, load_rounds, photo_number
        rounds, captions = load_rounds()[0][slice(*job.pop("photobook"))], load_captions()
        job["rounds"] = [r.to_json() for r in rounds]
        job["captions"] = {n: captions[n] for n in {photo_number(p) for r in rounds for side in r.photos for p in side}}
        boards = []
    elif "generated" in job:  # our own boards, safe to show on the public site
        boards = [generate_board(seed, 4 + seed % 3) for seed in range(*job.pop("generated"))]
    else:
        # Boards only. Whether people won is never sent, so a player cannot see the answer.
        # "split" is dev unless the job says otherwise. The locked halves also need SAMESKY_OPEN_TEST, see boards.py.
        boards = [g.board for g in load_human_games(job.pop("split", "dev"))[slice(*job.pop("dev_boards", [None]))]]
    job["boards"] = [b.to_json() for b in boards]
    source = ROOT / "src" / "samesky"
    names = tuple(name + job.get("slot", "") for name in GAMES)
    send(names, job, lambda d: shutil.copytree(source, d / "samesky", ignore=shutil.ignore_patterns("__pycache__")),
         (ROOT / "cloud" / "job.py").read_text(), [TRAIN[1] + job.get("trained_slot", "")] if job.get("trained") else [])


def train(job_path: str) -> None:
    def fill(data: Path) -> None:
        for name in ("train", "valid"):
            shutil.copy(ROOT / "data" / "training" / f"{name}.jsonl", data)
        shutil.copy(ROOT / "cloud" / "train.py", data)

    job = json.loads(Path(job_path).read_text())
    send(tuple(name + job.get("slot", "") for name in TRAIN), job, fill, START_TRAINING)


def pull(tag: str, slot: str = "") -> None:
    with tempfile.TemporaryDirectory() as tmp:
        kaggle("kernels", "output", f"{user()}/{GAMES[1]}{slot}", "-p", tmp)
        out = ROOT / "data" / "runs" / tag
        out.mkdir(parents=True, exist_ok=True)
        found: dict[str, list[str]] = {}
        for f in sorted(Path(tmp).glob(f"half*/{tag}/*.jsonl")):
            if f.name != "spend.jsonl":
                found.setdefault(f.name, []).extend(f.read_text().splitlines())
        for name, lines in found.items():
            (out / name).write_text("\n".join(lines) + "\n")
            print(name, len(lines), "games")
        if not found:
            print("no games in the output yet")


def pull_train(tag: str, slot: str = "") -> None:
    out = ROOT / "data" / "models" / tag
    out.mkdir(parents=True, exist_ok=True)
    print(kaggle("kernels", "output", f"{user()}/{TRAIN[1]}{slot}", "-p", str(out), "--file-pattern", "(adapter|log)"))


if __name__ == "__main__":
    action, *rest = sys.argv[1:]
    if action == "status":
        for kernel in (GAMES[1], GAMES[1] + "-2", TRAIN[1], TRAIN[1] + "-big"):
            print(kaggle("kernels", "status", f"{user()}/{kernel}", check=False).strip())
    else:
        {"push": push, "train": train, "pull": pull, "pull-train": pull_train}[action](*rest)
