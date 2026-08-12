import uuid
from dataclasses import dataclass, field

from app.engines.risk_engine import build_risk_signal_fields, compute_overall_score, get_top_drivers
from app.models.clause import RiskTier


@dataclass
class _FakeClause:
    """Lightweight stand-in for a Clause row -- rollup logic only touches
    id/category/risk_tier/explanation/section_number, so a real DB-backed
    model isn't needed for these pure-function tests."""
    risk_tier: RiskTier
    category: str = "liability"
    explanation: str = "test explanation"
    id: uuid.UUID = field(default_factory=uuid.uuid4)
    section_number: str = "1.1"


def make_clause(risk_tier: str, category: str = "liability", explanation: str = "test explanation"):
    return _FakeClause(risk_tier=RiskTier(risk_tier), category=category, explanation=explanation)


class TestRollupScoring:
    """Deterministic rollup -- no LLM needed (docs/13_testing_strategy.md)."""

    def test_all_high_risk_clauses(self):
        clauses = [make_clause(risk_tier="high", category="liability"),
                   make_clause(risk_tier="high", category="payment")]
        score = compute_overall_score(clauses)
        assert 70 <= score <= 100

    def test_all_low_risk_clauses(self):
        clauses = [make_clause(risk_tier="low") for _ in range(5)]
        score = compute_overall_score(clauses)
        assert score <= 20

    def test_deterministic_across_runs(self):
        clauses = [make_clause(risk_tier="high"), make_clause(risk_tier="medium")]
        scores = [compute_overall_score(clauses) for _ in range(10)]
        assert len(set(scores)) == 1  # Same input -> same output

    def test_top_drivers_identifies_highest(self):
        clauses = [make_clause(risk_tier="high", category="liability"),
                   make_clause(risk_tier="low", category="termination")]
        drivers = get_top_drivers(clauses, n=3)
        assert drivers[0]["category"] == "liability"

    def test_unscored_clauses_excluded_from_rollup(self):
        clauses = [make_clause(risk_tier="unscored"), make_clause(risk_tier="low")]
        score = compute_overall_score(clauses)
        # Unscored clauses don't affect the score
        assert score == compute_overall_score([make_clause(risk_tier="low")])


class TestRiskSignalFields:
    """T-113: which clauses generate a risk_signals row, and what it contains."""

    def test_high_risk_produces_signal(self):
        fields = build_risk_signal_fields("liability", "high", "capped at token amount")
        assert fields == {
            "signal_type": "liability_risk",
            "severity": "high",
            "description": "capped at token amount",
        }

    def test_medium_risk_produces_signal(self):
        fields = build_risk_signal_fields("payment", "medium", "tight payment window")
        assert fields["severity"] == "medium"
        assert fields["signal_type"] == "payment_risk"

    def test_low_risk_produces_no_signal(self):
        assert build_risk_signal_fields("delivery", "low", "fine") is None

    def test_unscored_produces_no_signal(self):
        assert build_risk_signal_fields("liability", "unscored", "") is None
