"""Players. Each one sees only its own view and the chat, and either talks or picks a dot."""
import hashlib
import json
from dataclasses import dataclass, field

import httpx

from .budget import Budget
from .perception import Eyes

RULES = """You are playing a two-player puzzle by text chat.

Each of you sees a circle with 7 dots in it. Your circles cover overlapping parts of the same \
picture, so some dots appear in both circles and the rest appear in only one. The overlap is \
shifted: a dot near the top of your circle may be lower down in your partner's. Size and shade \
are the same for both of you. You cannot see your partner's circle.

Goal: both pick the same dot. You win or lose together, and you each pick once.

Talk the way people chat: short messages about size, shade and where dots sit relative to each \
other. Your partner may not have the dot you describe, so check before picking: pick only once \
one of you has described a dot and the other has said they see it too. If they don't have it, \
try another. The bracketed numbers and the coordinates are private notes. Your partner's are \
different, so never mention them."""

HUMAN_STYLE = """

Play like an ordinary person doing this quickly online for a small payment: casual, a bit \
impatient, not always precise, and happy to pick once it seems about right."""

TURN = """Your circle (right and up are positive, the edge is 100 from the center):
{view}

Chat so far:
{chat}

{ask}"""

SCHEMA = {
    "type": "object",
    "properties": {
        "thought": {
            "type": "string",
            "description": "Private. One or two short sentences: which of your dots fits, what to do next.",
        },
        "message": {"type": "string", "description": "Chat message. Empty if you are picking."},
        "pick": {
            "type": "integer",
            "enum": list(range(8)),
            "description": "0 to keep talking, or the number of the dot you pick (1-7).",
        },
    },
    "required": ["thought", "message", "pick"],
    "additionalProperties": False,
}

FIRST_WORDS = """Your turn: send one message. Nobody can pick until you have both spoken. If your partner \
asked about a dot, say whether you see it. If you don't, say so and describe one of yours."""

BLOCKED = """Your last message was not sent because it quoted a dot number or coordinates: "{said}"
Say it again using only size, shade and where it sits, like "a small black one near the top left".

"""

# Saved with every game, so results from different wordings never get mixed up.
PROMPT_VERSION = hashlib.sha256((RULES + HUMAN_STYLE + TURN + FIRST_WORDS + BLOCKED + json.dumps(SCHEMA)).encode()).hexdigest()[:8]


@dataclass(frozen=True)
class Setup:
    """Everything that defines one kind of player. Saved with every game."""

    name: str
    model: str = "claude-haiku-5-5"
    effort: str = "low"
    thinking: bool = True
    human_style: bool = False
    eyes: Eyes = field(default_factory=Eyes)
    memory: int | None = None  # how many recent chat lines the player remembers


def prompt(setup: Setup, view: str, chat: list[tuple[int, str]], me: int, must_pick: bool, blocked: str = ""):
    recent = chat if setup.memory is None else chat[-setup.memory :]
    lines = [f"{'You' if p == me else 'Partner'}: {m}" for p, m in recent]
    if must_pick:
        ask = "Time is up. Pick a dot now."
    elif len({p for p, _ in chat}) < 2:
        ask = FIRST_WORDS
    else:
        ask = "Your turn: send one message, or pick a dot if you both agree on one."
    if blocked:
        ask = BLOCKED.format(said=blocked) + ask
    system = RULES + (HUMAN_STYLE if setup.human_style else "")
    return system, TURN.format(view=view, chat="\n".join(lines) or "(you go first)", ask=ask)


def reply_schema(chat, must_pick: bool, max_length: int | None = None) -> dict:
    """The reply format only offers moves that are legal right now."""
    if must_pick:
        legal = list(range(1, 8))
    elif len({p for p, _ in chat}) < 2:
        legal = [0]
    else:
        legal = list(range(8))
    fields = SCHEMA["properties"]
    limit = {"maxLength": max_length} if max_length else {}
    return SCHEMA | {
        "properties": {
            "thought": fields["thought"] | limit,
            "message": fields["message"] | limit,
            "pick": fields["pick"] | {"enum": legal},
        }
    }


class ClaudePlayer:
    def __init__(self, client, budget: Budget, setup: Setup):
        self.client, self.budget, self.setup = client, budget, setup

    async def act(self, view, chat, me, must_pick, blocked="") -> dict:
        self.budget.check()
        system, user = prompt(self.setup, view, chat, me, must_pick, blocked)
        reply = await self.client.messages.create(
            model=self.setup.model,
            max_tokens=4000,
            system=system,
            messages=[{"role": "user", "content": user}],
            thinking={"type": "adaptive" if self.setup.thinking else "disabled"},
            output_config={
                "effort": self.setup.effort,
                "format": {"type": "json_schema", "schema": reply_schema(chat, must_pick)},
            },
        )
        self.budget.add(self.setup.model, reply.usage.input_tokens, reply.usage.output_tokens)
        if reply.stop_reason != "end_turn":
            raise RuntimeError(f"stopped early: {reply.stop_reason}")
        return json.loads(next(b.text for b in reply.content if b.type == "text"))


class LocalPlayer:
    """Any OpenAI-style server (llama.cpp on a laptop, vLLM on Kaggle). Costs nothing.

    Small models ramble without a hard length limit. Claude's API does not accept one.
    """

    def __init__(self, client: httpx.AsyncClient, setup: Setup):
        self.client, self.setup = client, setup

    async def act(self, view, chat, me, must_pick, blocked="") -> dict:
        system, user = prompt(self.setup, view, chat, me, must_pick, blocked)
        reply = await self.client.post(
            "/v1/chat/completions",
            json={
                "model": self.setup.model,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                "max_tokens": 400 if not self.setup.thinking else 4000,
                "temperature": 0.8,
                "chat_template_kwargs": {"enable_thinking": self.setup.thinking},
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {"name": "turn", "schema": reply_schema(chat, must_pick, 280), "strict": True},
                },
            },
        )
        reply.raise_for_status()
        choice = reply.json()["choices"][0]
        if choice["finish_reason"] != "stop":
            raise RuntimeError(f"stopped early: {choice['finish_reason']}")
        return json.loads(choice["message"]["content"])
