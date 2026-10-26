"""What a recorded response cost (PB-DEC 036, 044). List prices per million tokens.

Anthropic: from the Claude API reference (cached 2026-10-06); the Batches API halves them. Cache writes cost 1.25x
input, cache reads 0.1x input (Opus 5.5: $0.20 against $4).

Google: from ai.google.dev/gemini-api/docs/pricing (read 2026-10-23), by the served model and the date the response
was recorded, since several prices double on a set date. Cached prompt tokens are billed at the caching price, and
thinking tokens as output. A response recorded on the free tier (before 2026-10-26, or without a "billing": "paid"
stamp) cost nothing.
"""
from __future__ import annotations

PRICES = {  # model: (input, output) USD per million tokens
    "claude-opus-5-5": (4.00, 20.00),
    "claude-fable-5-1": (10.00, 50.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),   # up to 100K-token prompts; 5x beyond (handled below)
}
CACHE_WRITE, CACHE_READ = 1.25, 0.10


# served model: [(valid through, input, output, cached input)], USD per 1M tokens, Standard paid tier
GEMINI = {
    "gemini-3.6-flash": [("2026-12-31", 0.75, 3.75, 0.075), ("9999-12-31", 1.50, 7.50, 0.15)],
    "gemini-3.8-flash": [("2026-12-31", 0.75, 3.75, 0.075), ("9999-12-31", 1.50, 7.50, 0.15)],
    "gemini-4-argon": [("2026-11-30", 2.00, 10.00, 0.10), ("9999-12-31", 4.00, 20.00, 0.20)],
    "gemini-3.1-pro-preview": [("9999-12-31", 2.00, 12.00, 0.20)],   # prompts up to 200k tokens
}


def gemini_cost(served: str, usage: dict, recorded_at: str, batch: bool = False) -> float:
    rows = next((v for k, v in GEMINI.items() if served.startswith(k)), None)
    if rows is None:
        raise KeyError(f"no price for {served}")
    day = recorded_at[:10]
    _, i, o, c = next(r for r in rows if day <= r[0])
    prompt = usage.get("promptTokenCount") or 0
    cached = usage.get("cachedContentTokenCount") or 0
    out = (usage.get("candidatesTokenCount") or 0) + (usage.get("thoughtsTokenCount") or 0)
    usd = ((prompt - cached) * i + cached * c + out * o) / 1e6
    return usd / 2 if batch else usd


def response_cost(provider: str, request_model: str, response: dict) -> float:
    """The cost of one recorded response, whichever provider served it."""
    if provider == "google":
        if response.get("billing") != "paid":
            return 0.0
        return gemini_cost(response.get("model") or request_model, response.get("usage", {}),
                           response.get("recorded_at", "9999-12-31"), bool(response.get("batch")))
    return cost(request_model, response.get("usage", {}), bool(response.get("batch")))


def cost(model: str, usage: dict, batch: bool) -> float:
    if model.startswith("gemini"):
        # an estimate for a planned call (no served model or date yet): today's price for the requested model
        rows = next((v for k, v in GEMINI.items() if model.startswith(k)), GEMINI["gemini-3.6-flash"])
        _, i, o, _ = rows[0]
        usd = ((usage.get("input_tokens") or 0) * i + (usage.get("output_tokens") or 0) * o) / 1e6
        return usd / 2 if batch else usd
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
