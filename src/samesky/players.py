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

FIELDS = {
    "thought": {"type": "string", "description": "Private. One short sentence: did you both see the same dot yet?"},
    "move": {"type": "string", "description": "talk to send a message, pick to choose your dot and finish."},
    "message": {"type": "string", "description": "Your chat message. Empty if you pick."},
    "pick": {"type": "integer", "description": "The number of the dot you pick. 0 if you talk."},
}

OPEN = "You go first. Describe one of your dots and ask if your partner has it."

REPLY = """Reply to your partner with one message. Say whether you see the dot they described. If you \
don't, say so and describe one of yours instead. Nobody can pick yet."""

NEXT = """Your turn. Have you both said you see the same dot? If yes, pick it. If not, or if anyone said \
no, send another message and keep looking."""

BLOCKED = """Your last message was not sent because it quoted a dot number or coordinates: "{said}"
Say it again using only size, shade and where it sits, like "a small black one near the top left".

"""

# Saved with every game, so results from different wordings never get mixed up.
PROMPT_VERSION = hashlib.sha256((RULES + HUMAN_STYLE + TURN + OPEN + REPLY + NEXT + BLOCKED + json.dumps(FIELDS)).encode()).hexdigest()[:8]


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
    elif not chat:
        ask = OPEN
    elif len({p for p, _ in chat}) < 2:
        ask = REPLY
    else:
        ask = NEXT
    if blocked:
        ask = BLOCKED.format(said=blocked) + ask
    system = RULES + (HUMAN_STYLE if setup.human_style else "")
    return system, TURN.format(view=view, chat="\n".join(lines) or "(nobody has spoken yet)", ask=ask)


def reply_schema(chat, must_pick: bool, max_length: int | None = None, thought: bool = True) -> dict:
    """The reply format only offers moves that are legal right now. Talk or pick is decided first."""
    moves = ["pick"] if must_pick else ["talk"] if len({p for p, _ in chat}) < 2 else ["talk", "pick"]
    limit = {"maxLength": max_length} if max_length else {}
    fields = {
        "thought": FIELDS["thought"] | limit,
        "move": FIELDS["move"] | {"enum": moves},
        "message": FIELDS["message"] | limit,
        "pick": FIELDS["pick"] | {"enum": list(range(8))},
    }
    if not thought:
        del fields["thought"]
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def read_reply(text: str) -> dict:
    reply = json.loads(text)
    talk = reply["move"] == "talk"
    return reply | {"message": reply["message"] if talk else "", "pick": 0 if talk else reply["pick"]}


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
        return read_reply(next(b.text for b in reply.content if b.type == "text"))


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
        return read_reply(choice["message"]["content"])
