import tiktoken

PRICING_PER_MILLION_TOKENS = {
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-3.5-turbo": {"input": 0.50, "output": 1.50},
    "gpt-4o": {"input": 2.50, "output": 10.00},
}


class CostTracker:

    def __init__(self, model: str = "gpt-4o-mini"):
        self.model = model
        self.total_input_tokens = 0
        self.total_output_tokens = 0

        try:
            self.encoding = tiktoken.encoding_for_model(model)
        except KeyError:
            self.encoding = tiktoken.get_encoding("cl100k_base")

    def count_tokens(self, text: str) -> int:
        
        return len(self.encoding.encode(text))

    def record_usage(self, input_tokens: int, output_tokens: int) -> None:
        
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens

    def estimate_cost(self) -> float:
        prices = PRICING_PER_MILLION_TOKENS.get(
            self.model, PRICING_PER_MILLION_TOKENS["gpt-4o-mini"]
        )
        input_cost = (self.total_input_tokens / 1_000_000) * prices["input"]
        output_cost = (self.total_output_tokens / 1_000_000) * prices["output"]
        return round(input_cost + output_cost, 6)

    def summary(self) -> dict:
        return {
            "model": self.model,
            "input_tokens": self.total_input_tokens,
            "output_tokens": self.total_output_tokens,
            "total_tokens": self.total_input_tokens + self.total_output_tokens,
            "estimated_cost_usd": self.estimate_cost(),
        }

    def reset(self) -> None:
        self.total_input_tokens = 0
        self.total_output_tokens = 0
