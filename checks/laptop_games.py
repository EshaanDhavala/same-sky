"""Play a trained model against itself on our own boards, on this laptop. A free way to read its chats.

    python checks/laptop_games.py data/models/tuned-v2/merged     needs: pip install torch transformers
"""
import asyncio
import sys

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from samesky.boards import generate_board
from samesky.game import play
from samesky.perception import Eyes
from samesky.players import dialogue, read_act

GAMES = 12
path = sys.argv[1]
device = "mps" if torch.backends.mps.is_available() else "cpu"
tok = AutoTokenizer.from_pretrained(path)
model = AutoModelForCausalLM.from_pretrained(path, dtype=torch.float16).to(device).eval()
DIGITS = [tok.convert_tokens_to_ids(str(d)) for d in range(1, 8)]
torch.manual_seed(0)


class LaptopPlayer:
    async def act(self, view, chat, me, must_pick, blocked=""):
        text = tok.apply_chat_template(dialogue(view, chat, me), tokenize=False, add_generation_prompt=True)
        ids = tok(text + ("pick " if must_pick else ""), return_tensors="pt", add_special_tokens=False).to(device)
        with torch.no_grad():
            if must_pick:
                odds = model(**ids).logits[0, -1, DIGITS].float().softmax(-1)
                return {"message": "", "pick": int(torch.multinomial(odds.cpu(), 1)) + 1}
            out = model.generate(**ids, max_new_tokens=150, do_sample=True, temperature=1.0, top_k=0, top_p=1.0)
        return read_act(tok.decode(out[0][ids.input_ids.shape[1]:], skip_special_tokens=True))


for seed in range(GAMES):
    board = generate_board(seed, 4 + seed % 3)
    player = LaptopPlayer()
    game = asyncio.run(play(board, (player, player), Eyes(), seed))
    print(seed, "won" if game["won"] else "lost", [e["data"] for e in game["events"]], flush=True)
