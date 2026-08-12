"""Pydantic schemas for the T-305 collusion detection API (POST /collusion/analyze)."""

from __future__ import annotations

from pydantic import BaseModel


class CollusionAnalyzeRequest(BaseModel):
    # Accepted for API-shape compatibility with docs/06_api_specification.md,
    # but currently unused: the T-207 synthetic dataset represents a single
    # 5-round demo scenario, and collusion signals like price-rotation only
    # become visible across multiple rounds, so the engine always analyzes
    # the full dataset rather than filtering to one tender.
    tender_id: str | None = None


class CollusionEdge(BaseModel):
    vendor_a_id: str
    vendor_a_name: str
    vendor_b_id: str
    vendor_b_name: str
    signal_type: str
    signals: list[str]
    strength: float


class CollusionCluster(BaseModel):
    cluster_id: int
    vendor_ids: list[str]
    vendor_names: list[str]


class CollusionVendor(BaseModel):
    id: str
    name: str


class CollusionAnalyzeResponse(BaseModel):
    vendors: list[CollusionVendor]
    clusters: list[CollusionCluster]
    graph_edges: list[CollusionEdge]
