"""Try the 20 practice rounds on this laptop. Free but slow (about a minute a round). The real run is on Kaggle.

Needs: llama-server -m data/models/qwen3.5-4B.gguf --port 8099 -c 24576 -np 8 -ngl 99 --jinja
"""
from samesky.photobook import PROMPT_VERSION, load_captions, load_rounds, play_many
from samesky.run import LOCAL_URL, RUNS

play_many(load_rounds()[0][:20], load_captions(), 1, RUNS / "004" / f"trial-{PROMPT_VERSION}.jsonl", "qwen3.5-4B", LOCAL_URL)
