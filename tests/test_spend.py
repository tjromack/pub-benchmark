"""What a recorded response cost (PB-DEC 036, 044): cache writes and reads priced apart, Gemini by served model and
date, free-tier responses at $0."""
import pytest

from pub_benchmark.spend import cost, gemini_cost, response_cost

GEM = {"promptTokenCount": 1_000_000, "cachedContentTokenCount": 0, "candidatesTokenCount": 100_000,
       "thoughtsTokenCount": 100_000}


def test_anthropic_cache_write_and_read_are_priced_apart():
    u = {"input_tokens": 0, "cache_creation_input_tokens": 1_000_000, "cache_read_input_tokens": 1_000_000,
         "output_tokens": 0}
    assert cost("claude-opus-5-5", u, batch=False) == pytest.approx(4 * 1.25 + 4 * 0.10)
    assert cost("claude-opus-5-5", u, batch=True) == pytest.approx((4 * 1.25 + 4 * 0.10) / 2)


def test_gemini_free_tier_responses_cost_nothing():
    assert response_cost("google", "gemini-3.5-flash", {"model": "gemini-3.6-flash", "usage": GEM}) == 0.0


def test_gemini_paid_by_served_model_and_thinking_as_output():
    r = {"model": "gemini-3.6-flash", "usage": GEM, "billing": "paid", "recorded_at": "2026-10-26"}
    assert response_cost("google", "gemini-3.5-flash", r) == pytest.approx(0.75 + 0.2 * 3.75)


def test_gemini_price_changes_on_its_date():
    assert gemini_cost("gemini-4-argon", GEM, "2026-11-30") == pytest.approx(2 + 0.2 * 10)
    assert gemini_cost("gemini-4-argon", GEM, "2026-12-01") == pytest.approx(4 + 0.2 * 20)
    assert gemini_cost("gemini-3.8-flash", GEM, "2027-01-01") == pytest.approx(1.5 + 0.2 * 7.5)


def test_gemini_cached_tokens_at_the_caching_price():
    u = {**GEM, "cachedContentTokenCount": 1_000_000, "candidatesTokenCount": 0, "thoughtsTokenCount": 0}
    assert gemini_cost("gemini-3.6-flash", u, "2026-10-26") == pytest.approx(0.075)
