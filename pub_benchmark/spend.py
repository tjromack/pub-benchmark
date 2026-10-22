"""What a recorded response cost (PB-DEC 036). List prices per million tokens from the Claude API reference
(cached 2026-10-06); the Batches API halves them. Cache writes cost 1.25x input, cache reads 0.1x input (Opus 5.5:
$0.20 against $4). Gemini free-tier calls cost nothing.
"""
from __future__ import annotations

PRICES = {  # model: (input, output) USD per million tokens
    "claude-opus-5-5": (4.00, 20.00),
    "claude-fable-5-1": (10.00, 50.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),   # up to 100K-token prompts; 5x beyond (handled below)
}
CACHE_WRITE, CACHE_READ = 1.25, 0.10


def cost(model: str, usage: dict, batch: bool) -> float:
    if model.startswith("gemini"):
        return 0.0
    base = next((v for k, v in PRICES.items() if model.startswith(k)), None)
    if base is None:
        raise KeyError(f"no price for {model}")
    i, o = base
    inp = usage.get("input_tokens") or 0
    cw = usage.get("cache_creation_input_tokens") or 0
    cr = usage.get("cache_read_input_tokens") or 0
    if model.startswith("claude-haiku-5-5") and inp + cw + cr > 100_000:
        i, o = i * 5, o * 5
    usd = (inp * i + cw * i * CACHE_WRITE + cr * i * CACHE_READ + (usage.get("output_tokens") or 0) * o) / 1e6
    return usd / 2 if batch else usd
