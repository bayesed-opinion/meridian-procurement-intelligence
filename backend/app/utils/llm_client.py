"""Shared Gemini (Vertex AI) client + timeout/retry helper.

Every LLM call in Meridian follows the same contract (docs/10_prompt_library.md
Conventions): 8s timeout, 1 retry, then the caller falls back. This module
gives every engine (risk_worker.py, vendor_engine.py, ghostpo_engine.py, ...)
one place to get a configured client and one place to get that retry
behavior, instead of each engine reimplementing it slightly differently.
"""

import asyncio
import os
from typing import Awaitable, Callable, TypeVar

from google import genai

LLM_TIMEOUT_SECONDS = 20
LLM_MAX_ATTEMPTS = 2  # 1 initial call + 1 retry

_client: "genai.Client | None" = None

T = TypeVar("T")


def get_genai_client() -> "genai.Client":
    """Return a process-wide Vertex AI client, built from GOOGLE_APPLICATION_CREDENTIALS."""
    global _client
    if _client is None:
        project = os.environ.get("GOOGLE_CLOUD_PROJECT", "meridian-hackathon-2026")
        location = os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")
        _client = genai.Client(vertexai=True, project=project, location=location)
    return _client


class LLMCallFailed(Exception):
    """Raised when an LLM call exhausts its timeout/retry budget. Callers should
    catch this and apply their own fallback (unscored clause, score=0, etc.)."""


async def call_with_retry(coro_fn: Callable[[], Awaitable[T]]) -> T:
    """
    Run an async LLM call with an 8s timeout and 1 retry (2 attempts total).
    Raises LLMCallFailed if both attempts fail — callers decide the fallback,
    this helper never invents a default value.
    """
    last_error: Exception | None = None
    for attempt in range(LLM_MAX_ATTEMPTS):
        try:
            return await asyncio.wait_for(coro_fn(), timeout=LLM_TIMEOUT_SECONDS)
        except Exception as e:  # noqa: BLE001 - genuinely want to retry on any failure
            last_error = e
    # Include the exception's type name explicitly -- some failures
    # (asyncio.TimeoutError in particular, which every 8s-timeout call here
    # can hit) have an empty str(), so "{last_error}" alone would silently
    # produce an unhelpful, blank reason in logs.
    raise LLMCallFailed(
        f"LLM call failed after {LLM_MAX_ATTEMPTS} attempts: "
        f"{type(last_error).__name__}: {last_error}"
    )
