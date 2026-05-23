"""LLM token cost calculation.

Pricing as of May 2026. Update via PR when providers change prices.
All prices in USD per 1M tokens.
"""

from __future__ import annotations

# (input_per_1m, output_per_1m) in USD
MODEL_PRICING: dict[str, tuple[float, float]] = {
    # OpenAI
    "gpt-4o": (2.50, 10.00),
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4-turbo": (10.00, 30.00),
    "gpt-4": (30.00, 60.00),
    "gpt-3.5-turbo": (0.50, 1.50),
    "o1-preview": (15.00, 60.00),
    "o1-mini": (3.00, 12.00),
    # Anthropic
    "claude-3-5-sonnet": (3.00, 15.00),
    "claude-3-5-haiku": (0.80, 4.00),
    "claude-3-opus": (15.00, 75.00),
    "claude-3-sonnet": (3.00, 15.00),
    "claude-3-haiku": (0.25, 1.25),
    # Google
    "gemini-1.5-pro": (1.25, 5.00),
    "gemini-1.5-flash": (0.075, 0.30),
    # Meta (via Together/Groq/Bedrock pricing)
    "llama-3.1-70b": (0.88, 0.88),
    "llama-3.1-8b": (0.18, 0.18),
    # Mistral
    "mistral-large": (3.00, 9.00),
    "mistral-small": (0.20, 0.60),
}


def _normalize(model: str) -> str:
    """Map model variants to canonical pricing key."""
    m = model.lower().strip()
    # Strip provider prefixes
    for prefix in ("openai/", "anthropic/", "google/", "meta/", "mistral/"):
        if m.startswith(prefix):
            m = m[len(prefix):]
    # Strip date suffixes (e.g. gpt-4o-2024-08-06 -> gpt-4o)
    parts = m.split("-")
    for i, p in enumerate(parts):
        if p.isdigit() and len(p) == 4:  # year
            m = "-".join(parts[:i])
            break
    return m


def calculate_cost(
    model: str,
    input_tokens: int,
    output_tokens: int,
) -> float:
    """Return USD cost for an LLM call. Returns 0.0 for unknown models."""
    key = _normalize(model)
    if key not in MODEL_PRICING:
        # Try fuzzy prefix match
        for known in MODEL_PRICING:
            if key.startswith(known) or known.startswith(key):
                key = known
                break
        else:
            return 0.0
    in_rate, out_rate = MODEL_PRICING[key]
    return (input_tokens / 1_000_000) * in_rate + (output_tokens / 1_000_000) * out_rate
