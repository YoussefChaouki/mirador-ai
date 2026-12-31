"""Tokens and cost of one analysis, as the API reports them for each call."""

from __future__ import annotations

from collections import OrderedDict

from langchain_core.callbacks import UsageMetadataCallbackHandler

# Dollars per million tokens, input then output. Cached input costs less, so the
# result is an upper bound. Source: developers.openai.com, 2026-12-30.
_USD_PER_MILLION = {"gpt-6-luna": (0.10, 0.50)}

# An analysis that fails never collects its counter: drop the oldest ones.
_MAX_OPEN_SESSIONS = 100
_counters: OrderedDict[str, UsageMetadataCallbackHandler] = OrderedDict()


def usage_counter(session_id: str) -> UsageMetadataCallbackHandler:
    """Return the callback that adds up the calls of a session."""
    counter = _counters.setdefault(session_id, UsageMetadataCallbackHandler())
    while len(_counters) > _MAX_OPEN_SESSIONS:
        _counters.popitem(last=False)
    return counter


def collect_usage(session_id: str) -> tuple[int, float | None]:
    """Return the tokens and dollars of a session, and forget it.

    The cost is ``None`` when the price of a model is unknown. Embeddings are
    not counted.
    """
    counter = _counters.pop(session_id, None)
    tokens, cost = 0, 0.0
    priced = True
    for model, usage in (counter.usage_metadata if counter else {}).items():
        tokens += usage["total_tokens"]
        price = next((p for name, p in _USD_PER_MILLION.items() if model.startswith(name)), None)
        if price is None:
            priced = False
            continue
        cost += (usage["input_tokens"] * price[0] + usage["output_tokens"] * price[1]) / 1e6
    return tokens, round(cost, 6) if priced else None
