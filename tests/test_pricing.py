"""Unit tests for pricing module."""
from __future__ import annotations

from agentops_cookbook.pricing import calculate_cost


def test_gpt4o_mini_cost():
    # 1M input tokens at $0.15 + 1M output at $0.60 = $0.75
    assert calculate_cost("gpt-4o-mini", 1_000_000, 1_000_000) == 0.75


def test_claude_opus_cost():
    # 100k input at $15/M + 50k output at $75/M = 1.50 + 3.75 = 5.25
    cost = calculate_cost("claude-3-opus", 100_000, 50_000)
    assert abs(cost - 5.25) < 0.001


def test_unknown_model_returns_zero():
    assert calculate_cost("totally-fake-model-xyz", 1000, 1000) == 0.0


def test_provider_prefix_stripped():
    a = calculate_cost("openai/gpt-4o", 1000, 1000)
    b = calculate_cost("gpt-4o", 1000, 1000)
    assert a == b > 0


def test_date_suffix_stripped():
    a = calculate_cost("gpt-4o-2024-08-06", 1000, 1000)
    b = calculate_cost("gpt-4o", 1000, 1000)
    assert a == b > 0
