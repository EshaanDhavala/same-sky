"""Hard spending cap. Every paid call goes through here."""
PRICES = {  # dollars per million tokens (input, output), prompts under 100K tokens
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-opus-5-5": (4.00, 20.00),
}


class OverBudget(RuntimeError):
    pass


class Budget:
    def __init__(self, cap: float):
        self.cap, self.spent, self.calls = cap, 0.0, 0

    def check(self) -> None:
        if self.spent >= self.cap:
            raise OverBudget(f"Spent ${self.spent:.3f} of the ${self.cap:.2f} cap")

    def add(self, model: str, input_tokens: int, output_tokens: int) -> None:
        price_in, price_out = PRICES[model]
        self.spent += (input_tokens * price_in + output_tokens * price_out) / 1e6
        self.calls += 1
