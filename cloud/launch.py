"""Send games to Kaggle and bring the transcripts back. Uploads are private.

    python cloud/launch.py push JOB.json     JOB.json names the model, setups, boards and repeats
    python cloud/launch.py status
    python cloud/launch.py pull TAG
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


def kaggle(*args, check=True) -> str:
    done = subprocess.run([KAGGLE, *args], capture_output=True, text=True)
    if check and done.returncode:
        sys.exit(done.stdout + done.stderr)
    return done.stdout + done.stderr


def user() -> str:
    lines = kaggle("config", "view").splitlines()
    return next(line.split(":", 1)[1].strip() for line in lines if "username" in line)


def push(job_path: str) -> None:
    from samesky.boards import load_human_games

    job = json.loads(Path(job_path).read_text())
    first, last = job.pop("dev_boards")
    # Boards only. Whether people won is never sent, so a player cannot see the answer.
    job["boards"] = [g.board.to_json() for g in load_human_games("dev")[first:last]]
    with tempfile.TemporaryDirectory() as tmp:
        data, kernel = Path(tmp, "data"), Path(tmp, "kernel")
        shutil.copytree(ROOT / "src" / "samesky", data / "samesky", ignore=shutil.ignore_patterns("__pycache__"))
        (data / "job.json").write_text(json.dumps(job))
        (data / "dataset-metadata.json").write_text(json.dumps(
            {"title": "same-sky-job", "id": f"{user()}/same-sky-job", "licenses": [{"name": "other"}]}))
        if "403" in (made := kaggle("datasets", "status", f"{user()}/same-sky-job", check=False)) or "404" in made:
            print(kaggle("datasets", "create", "-p", str(data), "--dir-mode", "zip"))
        else:
            print(kaggle("datasets", "version", "-p", str(data), "-m", job["tag"], "--dir-mode", "zip"))
        kernel.mkdir()
        shutil.copy(ROOT / "cloud" / "job.py", kernel / "job.py")
        (kernel / "kernel-metadata.json").write_text(json.dumps({
            "id": f"{user()}/same-sky-games", "title": "same-sky-games", "code_file": "job.py",
            "language": "python", "kernel_type": "script", "is_private": True, "enable_gpu": True,
            "enable_internet": True, "dataset_sources": [f"{user()}/same-sky-job"],
            "competition_sources": [], "kernel_sources": []}))
        for _ in range(60):  # the kernel must not start before the upload is ready
            if "ready" in kaggle("datasets", "status", f"{user()}/same-sky-job", check=False):
                break
            time.sleep(5)
        time.sleep(20)
        print(kaggle("kernels", "push", "-p", str(kernel), "--accelerator", "NvidiaTeslaT4"))


def pull(tag: str) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        kaggle("kernels", "output", f"{user()}/same-sky-games", "-p", tmp)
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


if __name__ == "__main__":
    action = sys.argv[1]
    if action == "push":
        push(sys.argv[2])
    elif action == "pull":
        pull(sys.argv[2])
    else:
        print(kaggle("kernels", "status", f"{user()}/same-sky-games", check=False))
