"""Shared Postgres ENUM types, per docs/05_database_design.md section 4 (CONSTRAINTS).

risk_source_type includes 'invoice' per T-101/T-118 AC (folded-in invoice reconciliation).
"""
import enum


class ContractStatus(str, enum.Enum):
    uploading = "uploading"
    processing = "processing"
    extracting = "extracting"
    segmenting = "segmenting"
    scoring = "scoring"
    scored = "scored"
    error = "error"


class RiskTier(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"
    unscored = "unscored"


class ConfidenceLevel(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"


class RiskSourceType(str, enum.Enum):
    clause = "clause"
    vendor_history = "vendor_history"
    po = "po"
    invoice = "invoice"


class SeverityLevel(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class ActorType(str, enum.Enum):
    user = "user"
    ai = "ai"


class VoiceContext(str, enum.Enum):
    dashboard = "dashboard"
    contract = "contract"
    vendor = "vendor"
    negotiation_sim = "negotiation_sim"
    ghostpo = "ghostpo"
    audit = "audit"
