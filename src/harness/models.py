"""Anthropic model wrapper with exact token accounting and cost estimation.

Uses the official Anthropic SDK (Messages API). Calls are streamed and the final
message is collected, so long thinking on hard problems does not time out. Sampling
parameters (`temperature` etc.) are not sent: API version 2026-10-21 rejects them.

Thinking is turned on for every model, but the API parameter differs by generation
(see `thinking` in config/models.yaml): the Claude 5 / 5.5 / Fable models think
adaptively when the parameter is omitted (and some reject any attempt to turn it off);
Claude 4.6 - 4.8 need an explicit `{type: adaptive}`; Claude 4.5 models predate
adaptive thinking and take `{type: enabled, budget_tokens: N}` with N < max_tokens.
`thinking=True` (the `--thinking` flag) sends adaptive thinking explicitly to models
that accept it; it is kept for backward compatibility of the cache key.

Transient API failures (rate limits, overload, connection errors) are retried with
exponential backoff on top of the SDK's own retries, so a long sweep survives a 429.

NOTE: model ids and prices live in config/models.yaml. Verify prices against the
official pricing page; token counts here are exact (from response.usage).
"""
from __future__ import annotations

import random
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional

import yaml

CONFIG = Path(__file__).resolve().parents[2] / "config" / "models.yaml"

SYSTEM_PROMPT = (
    "You are a careful mathematician. Solve the problem step by step, then give the "
    "final answer on its own line in the form \\boxed{ANSWER}. Put only the final "
    "answer inside \\boxed{}."
)

THINKING_MODES = ("default", "adaptive", "budget")
# tokens kept free of thinking for the visible answer when `thinking: budget`
BUDGET_RESERVE = 4000
BUDGET_MIN = 1024

# transient HTTP statuses worth retrying (rate limit, overload, server errors)
RETRY_STATUSES = {408, 409, 429, 500, 502, 503, 504, 529}
MAX_ATTEMPTS = 6


@dataclass
class ModelSpec:
    alias: str
    id: str
    label: str
    price_in: float    # USD per 1M input tokens
    price_out: float   # USD per 1M output tokens
    max_tokens: int
    thinking: str = "default"  # default | adaptive | budget


@dataclass
class Completion:
    text: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    latency_s: float
    model_id: str
    stop_reason: str = ""  # "max_tokens" = truncated, "refusal" = declined
    ts: str = ""           # UTC time of the API call (empty for pre-Dec-2026 caches)


def load_model_specs() -> Dict[str, ModelSpec]:
    with open(CONFIG, encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    specs: Dict[str, ModelSpec] = {}
    for alias, d in raw.items():
        mode = str(d.get("thinking", "default"))
        if mode not in THINKING_MODES:
            raise ValueError(
                f"{alias}: thinking must be one of {THINKING_MODES}, got {mode!r}"
            )
        specs[alias] = ModelSpec(
            alias=alias,
            id=d["id"],
            label=d.get("label", d["id"]),
            price_in=float(d["price_in_per_mtok"]),
            price_out=float(d["price_out_per_mtok"]),
            max_tokens=int(d.get("max_tokens", 4096)),
            thinking=mode,
        )
    return specs


def thinking_param(spec: ModelSpec, explicit: bool = False) -> Optional[dict]:
    """The `thinking` request parameter for this model, or None to omit it."""
    if spec.thinking == "budget":
        budget = max(BUDGET_MIN, spec.max_tokens - BUDGET_RESERVE)
        return {"type": "enabled", "budget_tokens": budget}
    if spec.thinking == "adaptive" or explicit:
        return {"type": "adaptive"}
    return None


def _is_transient(exc: Exception) -> bool:
    import anthropic

    if isinstance(exc, (anthropic.APIConnectionError, anthropic.APITimeoutError)):
        return True
    status = getattr(exc, "status_code", None)
    return status in RETRY_STATUSES


class ClaudeRunner:
    """Thin wrapper around the Anthropic client for one completion at a time."""

    def __init__(self, thinking: bool = False):
        from anthropic import Anthropic  # imported lazily so tests don't need a key

        # reads ANTHROPIC_API_KEY from env; SDK retries plus our backoff loop
        self.client = Anthropic(max_retries=3)
        self.thinking = thinking

    def complete(self, spec: ModelSpec, problem: str) -> Completion:
        kwargs = dict(
            model=spec.id,
            max_tokens=spec.max_tokens,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": problem}],
        )
        think = thinking_param(spec, explicit=self.thinking)
        if think is not None:
            kwargs["thinking"] = think

        ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
        t0 = time.time()
        for attempt in range(MAX_ATTEMPTS):
            try:
                # streamed, so a large max_tokens (long thinking on hard sets)
                # cannot hit the non-streaming request timeout
                with self.client.messages.stream(**kwargs) as stream:
                    msg = stream.get_final_message()
                break
            except Exception as e:  # noqa: BLE001 - classified below
                if attempt == MAX_ATTEMPTS - 1 or not _is_transient(e):
                    raise
                wait = min(120.0, 5.0 * 2 ** attempt) + random.uniform(0, 2)
                print(f"[retry] {spec.id}: {type(e).__name__}; waiting {wait:.0f}s")
                time.sleep(wait)
        latency = time.time() - t0

        text = "".join(
            block.text for block in msg.content if getattr(block, "type", "") == "text"
        )
        in_tok = msg.usage.input_tokens
        out_tok = msg.usage.output_tokens
        cost = in_tok / 1e6 * spec.price_in + out_tok / 1e6 * spec.price_out
        return Completion(
            text=text,
            input_tokens=in_tok,
            output_tokens=out_tok,
            cost_usd=cost,
            latency_s=latency,
            model_id=spec.id,
            stop_reason=msg.stop_reason or "",
            ts=ts,
        )
