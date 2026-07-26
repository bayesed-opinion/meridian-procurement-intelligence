"""Importing this module registers every model on Base.metadata -- required
for Alembic autogenerate to see the full schema.
"""
from app.models.audit_log import AuditLog
from app.models.clause import Clause
from app.models.collusion import CollusionSignal
from app.models.contract import Contract
from app.models.counterfactual import Counterfactual
from app.models.demo_cache import DemoCache
from app.models.ghost_po import GhostPOScore
from app.models.invoice import Invoice
from app.models.project import Project
from app.models.purchase_order import PurchaseOrder
from app.models.risk_signal import RiskSignal
from app.models.tender import Tender
from app.models.user import User
from app.models.vendor import Vendor
from app.models.vendor_history import VendorHistory
from app.models.vendor_score import VendorScore
from app.models.voice_session import VoiceSession

__all__ = [
    "AuditLog",
    "Clause",
    "CollusionSignal",
    "Contract",
    "Counterfactual",
    "DemoCache",
    "GhostPOScore",
    "Invoice",
    "Project",
    "PurchaseOrder",
    "RiskSignal",
    "Tender",
    "User",
    "Vendor",
    "VendorHistory",
    "VendorScore",
    "VoiceSession",
]
