"""Fine-tune a small open model on human games. cloud/launch.py starts one copy per Kaggle GPU.

Only the person's own words and pick are learned. Saves the epoch with the lowest loss on held-out training games.
"""
import json
import math
import os
import random
import time
from pathlib import Path

CONFIG = next(Path("/kaggle/input").rglob("job.json"))
OUT = Path("/kaggle/working")
job = json.loads(CONFIG.read_text())

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")  # less wasted GPU memory; set before torch
import contextlib

import torch
import torch.distributed as dist
import torch.nn.functional as F
from peft import LoraConfig, get_peft_model
from torch.nn.parallel import DistributedDataParallel
from transformers import AutoModelForCausalLM, AutoTokenizer

dist.init_process_group("nccl")
rank, world = dist.get_rank(), dist.get_world_size()
torch.cuda.set_device(rank)
random.seed(0)
torch.manual_seed(0)

tok = AutoTokenizer.from_pretrained(job["hf_model"])
END = tok.convert_tokens_to_ids("<|im_end|>")


def encode(messages):
    ids, learn = [], []
    for m in messages:
        head = tok(f"<|im_start|>{m['role']}\n", add_special_tokens=False).input_ids
        body = tok(m["content"], add_special_tokens=False).input_ids + [END]
        tail = tok("\n", add_special_tokens=False).input_ids
        mine = m["role"] == "assistant"
        ids += head + body + tail
        learn += [False] * len(head) + [mine] * len(body) + [False] * len(tail)
    return ids, learn


def load(name):
    return [encode(json.loads(line)["messages"]) for line in (CONFIG.parent / f"{name}.jsonl").open()]


def batches(rows, size, shuffle):
    order = sorted(range(len(rows)), key=lambda i: len(rows[i][0]) + (random.random() * 40 if shuffle else 0))
    groups = [order[i:i + size] for i in range(0, len(order), size)]
    groups = groups[: len(groups) // world * world]
    if shuffle:
        random.shuffle(groups)  # same seed on both GPUs, so they agree on the order
    for g in groups[rank::world]:
        longest = max(len(rows[i][0]) for i in g)
        ids = torch.tensor([rows[i][0] + [END] * (longest - len(rows[i][0])) for i in g])
        learn = torch.tensor([rows[i][1] + [False] * (longest - len(rows[i][1])) for i in g])
        there = torch.tensor([[1] * len(rows[i][0]) + [0] * (longest - len(rows[i][0])) for i in g])
        yield ids.cuda(), learn.cuda(), there.cuda()


class Learner(torch.nn.Module):
    def __init__(self, model):
        super().__init__()
        self.model = model

    def forward(self, ids, learn, there):
        inner = self.model.get_base_model()
        hidden = inner.model(input_ids=ids, attention_mask=there, use_cache=False).last_hidden_state
        logits = inner.lm_head(hidden[:, :-1][learn[:, 1:]]).float()
        return logits, ids[:, 1:][learn[:, 1:]]


small = {}
if job.get("four_bit"):  # squeeze the frozen weights to 4 bits, so a bigger model fits on one free GPU
    from transformers import BitsAndBytesConfig
    small["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                                      bnb_4bit_compute_dtype=torch.float16)
model = AutoModelForCausalLM.from_pretrained(job["hf_model"], dtype=torch.float16, attn_implementation="sdpa",
                                             device_map={"": rank}, **small)
# Base models can ship with a blank stop marker, identical to thousands of unused tokens. A model cannot learn to
# stop with one of those: it picks between the copies at random and rambles.
with torch.no_grad():
    table = model.get_input_embeddings().weight.cpu().float()  # not on the GPU: a bigger model leaves no room there
    table /= table.norm(dim=1, keepdim=True).clamp(min=1e-12)
    twins = int((table @ table[END] > 0.95).sum()) - 1
    del table
assert twins == 0, f"the stop marker looks the same as {twins} other tokens, use another model"
model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
model.enable_input_require_grads()
model = get_peft_model(model, LoraConfig(r=job.get("rank", 32), lora_alpha=job.get("rank", 32) * 2, lora_dropout=0.05,
                                         target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                                                         "gate_proj", "up_proj", "down_proj"]))
for p in model.parameters():
    if p.requires_grad:
        p.data = p.data.float()
learner = DistributedDataParallel(Learner(model), device_ids=[rank])

train, valid = load("train"), load("valid")
if job.get("limit"):
    train, valid = train[: job["limit"]], valid[: job["limit"] // 4]
if job.get("longest_only"):  # memory test: only the longest chats, the batches most likely to run out of room
    train = sorted(train, key=lambda r: -len(r[0]))[: job["longest_only"]]
    valid = sorted(valid, key=lambda r: -len(r[0]))[: job["longest_only"] // 4]
size, epochs, lr = job.get("batch", 8), job.get("epochs", 3), job.get("lr", 2e-4)
weights = [p for p in model.parameters() if p.requires_grad]
opt = torch.optim.AdamW(weights, lr=lr, weight_decay=0.01)
scaler = torch.amp.GradScaler("cuda")
steps = epochs * (len(train) // size // world)
warm = max(1, steps // 20)
sched = torch.optim.lr_scheduler.LambdaLR(
    opt, lambda s: min((s + 1) / warm, 0.5 * (1 + math.cos(math.pi * min(1, s / max(1, steps))))))


@torch.no_grad()
def check():
    """Loss on held-out games, and how often the model's favourite pick is the one the person made, and how likely
    it is to stop where the person stopped."""
    learner.eval()
    digits = torch.tensor([tok.convert_tokens_to_ids(str(d)) for d in range(1, 8)]).cuda()
    total = torch.zeros(6).cuda()
    for batch in batches(valid, size, False):
        with torch.autocast("cuda", dtype=torch.float16):
            logits, target = learner.module(*batch)
        total[0] += F.cross_entropy(logits, target, reduction="sum")
        total[1] += len(target)
        ends = (target[1:] == END) & torch.isin(target[:-1], digits)  # the number just before the end of a pick
        at = ends.nonzero().flatten()
        total[2] += (digits[logits[at][:, digits].argmax(-1)] == target[at]).sum()
        total[3] += len(at)
        stops = target == END
        total[4] += logits[stops].softmax(-1)[:, END].sum()
        total[5] += stops.sum()
    dist.all_reduce(total)
    learner.train()
    return (total[0] / total[1]).item(), (total[2] / total[3].clamp(min=1)).item(), (total[4] / total[5]).item()


def say(**row):
    if rank == 0:
        row = {k: round(v, 5) if isinstance(v, float) else v for k, v in row.items()}
        print(json.dumps(row), flush=True)
        with (OUT / "training_log.jsonl").open("a") as f:
            f.write(json.dumps(row) + "\n")


start, step, best = time.time(), 0, None
loss, hit, stop = check()
say(step=0, valid_loss=loss, pick_match=hit, stop_chance=stop, chats=len(train), longest=max(len(r[0]) for r in train))
for epoch in range(1, epochs + 1):
    seen = 0.0
    for batch in batches(train, size, True):
        # A batch can be run in smaller pieces to save memory. Each piece's loss is weighted by its share of the
        # batch's learned words, so the summed gradient equals the whole batch's.
        piece = job.get("micro") or size
        learned = batch[1][:, 1:].sum().clamp(min=1)
        loss = 0.0
        starts = range(0, len(batch[0]), piece)
        for k in starts:
            part = [t[k:k + piece] for t in batch]
            quiet = learner.no_sync() if k + piece < len(batch[0]) else contextlib.nullcontext()
            with quiet, torch.autocast("cuda", dtype=torch.float16):
                logits, target = learner(*part)
                part_loss = F.cross_entropy(logits, target, reduction="sum") / learned if len(target) else logits.sum() * 0
            scaler.scale(part_loss).backward()
            loss += part_loss.detach()
        scaler.unscale_(opt)
        torch.nn.utils.clip_grad_norm_(weights, 1.0)
        scaler.step(opt)
        scaler.update()
        opt.zero_grad(set_to_none=True)
        sched.step()
        step, seen = step + 1, seen + loss.item()
        if step % 50 == 0:
            say(step=step, of=steps, train_loss=seen / 50, minutes=(time.time() - start) / 60)
            seen = 0.0
    loss, hit, stop = check()
    say(epoch=epoch, valid_loss=loss, pick_match=hit, stop_chance=stop, minutes=(time.time() - start) / 60)
    if best is None or loss < best:
        best = loss
        if rank == 0:
            model.save_pretrained(OUT / "adapter")
dist.barrier()

if rank == 0:
    tok.eos_token = "<|im_end|>"
    tok.chat_template = (
        "{% for m in messages %}<|im_start|>{{ m['role'] }}\n{{ m['content'] }}<|im_end|>\n{% endfor %}"
        "{% if add_generation_prompt %}<|im_start|>assistant\n{% endif %}")
    (OUT / "adapter" / "chat_template.jinja").write_text(tok.chat_template)
    say(peak_gpu_gb=torch.cuda.max_memory_allocated() / 1e9)
    if not job.get("four_bit"):  # join the best adapter to the base model, so it can be served like any other
        from peft import PeftModel

        del learner, model, opt
        torch.cuda.empty_cache()
        base = AutoModelForCausalLM.from_pretrained(job["hf_model"], dtype=torch.float16).cuda()
        merged = PeftModel.from_pretrained(base, OUT / "adapter").merge_and_unload()
        merged.generation_config.eos_token_id = END
        merged.save_pretrained(OUT / "merged", safe_serialization=True)
        tok.save_pretrained(OUT / "merged")
    say(done=True, best_valid_loss=best, minutes=(time.time() - start) / 60)
dist.barrier()
dist.destroy_process_group()
