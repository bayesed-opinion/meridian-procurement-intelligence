"""T-305: Collusion Detection Engine tests.

Runs the engine against the real T-207 synthetic dataset (not mocked -- the
whole point is verifying the rule-weighted scoring + Louvain clustering
actually recovers the planted Cluster A / Cluster B structure from
data/generated/collusion_bids.json) and re-checks the AC from
docs/02_ticket_breakdown.md inline.
"""

import time

from app.engines.collusion_engine import analyze_collusion

CLUSTER_A_NAMES = {"AlphaBuilders", "AlphaCon", "AlfaWorks"}
CLUSTER_B_NAMES = {"MetalWorks", "SteelStar", "IronCore", "AlloyCraft"}


def test_recovers_exactly_two_clusters():
    result = analyze_collusion()
    assert len(result["clusters"]) == 2, "AC: 2 distinct clusters"


def test_cluster_membership_matches_planted_groups():
    result = analyze_collusion()
    found_vendor_sets = [set(c["vendor_names"]) for c in result["clusters"]]
    assert CLUSTER_A_NAMES in found_vendor_sets, "Cluster A (3 vendors) not recovered correctly"
    assert CLUSTER_B_NAMES in found_vendor_sets, "Cluster B (4 vendors) not recovered correctly"


def test_no_independent_vendors_leak_into_a_cluster():
    result = analyze_collusion()
    all_clustered_names = {name for c in result["clusters"] for name in c["vendor_names"]}
    assert all_clustered_names == CLUSTER_A_NAMES | CLUSTER_B_NAMES, \
        "An independent vendor was pulled into a cluster (or a colluding vendor was dropped)"


def test_every_edge_has_signal_type_and_strength():
    result = analyze_collusion()
    assert len(result["graph_edges"]) > 0
    for edge in result["graph_edges"]:
        assert edge["signal_type"], "AC: each edge must have a signal_type"
        assert 0 < edge["strength"] <= 1.0, "AC: each edge must have a strength"
        assert edge["signal_type"] in edge["signals"]


def test_no_cross_cluster_edges():
    result = analyze_collusion()
    for edge in result["graph_edges"]:
        a_in_cluster_a = edge["vendor_a_name"] in CLUSTER_A_NAMES
        b_in_cluster_a = edge["vendor_b_name"] in CLUSTER_A_NAMES
        assert a_in_cluster_a == b_in_cluster_a, \
            f"Cross-cluster edge found: {edge['vendor_a_name']} -- {edge['vendor_b_name']}"


def test_deterministic_across_runs():
    result1 = analyze_collusion()
    result2 = analyze_collusion()
    assert result1 == result2, "AC: deterministic"


def test_latency_within_ac():
    start = time.perf_counter()
    analyze_collusion()
    elapsed = time.perf_counter() - start
    assert elapsed <= 3.0, f"AC: 1-3s latency, got {elapsed:.2f}s"
