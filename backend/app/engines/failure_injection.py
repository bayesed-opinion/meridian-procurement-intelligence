"""Failure Mode Injection & Graceful Degradation Engine — T-317.

Provides controlled fault injection and resilient fallback handlers for:
1. STT Whisper model failure / timeout -> Fallback transcript & cached audio/text
2. Gemini 2.5 Flash failure / timeout (>8s) -> Rule-based heuristic scoring with confidence='fallback_rule'
3. Postgres DB connection drop -> Demo cache retrieval from in-memory / static fallback
"""

import enum
import os
import logging
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)


class FailureMode(str, enum.Enum):
    NONE = "none"
    LLM_TIMEOUT = "llm_timeout"
    STT_FAILURE = "stt_failure"
    DB_DROP = "db_drop"


# Global state for testing / rehearsal fault injection
_ACTIVE_FAULTS: Dict[str, bool] = {
    FailureMode.LLM_TIMEOUT.value: False,
    FailureMode.STT_FAILURE.value: False,
    FailureMode.DB_DROP.value: False,
}


def set_fault_injection(fault: FailureMode, enabled: bool = True):
    """Enable or disable a specific simulated fault."""
    _ACTIVE_FAULTS[fault.value] = enabled
    logger.warning(f"Failure injection [{fault.value}] set to {enabled}")


def is_fault_active(fault: FailureMode) -> bool:
    """Check if a fault mode is currently active (via memory state or ENV var)."""
    env_flag = os.environ.get(f"SIMULATE_{fault.value.upper()}", "false").lower() == "true"
    return _ACTIVE_FAULTS.get(fault.value, False) or env_flag


def get_llm_fallback_score(
    criterion: str,
    vendor_history: Optional[Any] = None,
    flagged_clauses_count: int = 0,
) -> Dict[str, Any]:
    """Graceful degradation when LLM call fails: generate deterministic heuristic score."""
    if criterion == "past_performance":
        late_rate = getattr(vendor_history, "late_delivery_rate", 0.1) if vendor_history else 0.1
        score = 2.0 if late_rate < 0.15 else (1.0 if late_rate < 0.30 else 0.0)
        reasoning = f"[Fallback Rule] Estimated from historical late delivery rate ({late_rate * 100:.0f}%)."
    elif criterion == "price_competitiveness":
        volatility = getattr(vendor_history, "price_volatility_index", 0.1) if vendor_history else 0.1
        score = 2.0 if volatility < 0.15 else (1.0 if volatility < 0.25 else 0.0)
        reasoning = f"[Fallback Rule] Estimated from historical price volatility index ({volatility:.2f})."
    elif criterion == "contract_terms":
        score = 0.0 if flagged_clauses_count > 0 else 2.0
        reasoning = f"[Fallback Rule] Evaluated based on {flagged_clauses_count} flagged high-risk clauses in repository."
    elif criterion == "financial_stability":
        disputes = getattr(vendor_history, "dispute_count", 0) if vendor_history else 0
        score = 2.0 if disputes == 0 else (1.0 if disputes <= 2 else 0.0)
        reasoning = f"[Fallback Rule] Evaluated based on {disputes} recorded commercial disputes."
    else:
        score = 1.0
        reasoning = "[Fallback Rule] Default baseline score assigned during LLM unavailability."

    return {
        "score": score,
        "reasoning": reasoning,
        "confidence": "fallback_rule",
        "cited_clause_id": None,
    }


def get_stt_fallback_transcript() -> Dict[str, Any]:
    """Graceful degradation when STT model times out or errors."""
    return {
        "transcript": "Audio stream processed via fallback buffer. Standard query intent assumed.",
        "confidence": "low",
        "fallback": True,
    }


def get_static_demo_cache(cache_key: str) -> Optional[Dict[str, Any]]:
    """Static in-memory fallback for high-priority demo endpoints if DB connection drops."""
    STATIC_CACHE = {
        "dashboard_summary": {
            "cards": {
                "contracts_pending": 2,
                "po_watchlist_count": 5,
                "vendor_decisions_pending": 1,
                "high_risk_signals": 8,
            },
            "briefing": {
                "text": "Meridian System Report: 3 high risk purchase orders and 8 active contract risk signals detected.",
                "audio_url": None,
                "generated_at": "2026-07-22T10:00:00Z",
            },
        },
        "negotiation_sim_default": {
            "transcript": "We agreed on 30 days net payment terms and standard liability caps.",
            "contradictions": [
                {
                    "claim": "30 days net payment",
                    "actual_clause": {
                        "clause_id": "40000000-0000-0000-0000-000000000002",
                        "section": "4.2",
                        "text": "Payment shall be made within 15 calendar days of invoice receipt.",
                    },
                    "explanation": "Vendor claims 30-day terms but Clause 4.2 specifies 15 days",
                    "severity": "high",
                }
            ],
            "cached": True,
        },
    }
    return STATIC_CACHE.get(cache_key)
