"""T-305: Collusion Detection Engine.

Rule-weighted (not LLM) pairwise signal scoring over the T-207 synthetic bid
dataset (data/generated/collusion_bids.json), followed by Louvain community
detection on the resulting similarity graph.

Deliberately mirrors Ghost PO's design philosophy (docs/meridian-blueprint.md
5.5): "collusion detection should look like real fraud-analytics engineering,
not an LLM guessing." Every edge in the output graph carries the specific
signal(s) that produced it, so a flagged vendor pair is always citable back to
a concrete shared attribute or behavioral pattern -- never an unexplained score.

Scope note: this engine reads the bid dataset directly from the generated JSON
file rather than a DB table (no `bids` table exists in the schema -- see T-207)
and returns its result in-memory rather than writing to `collusion_signals`.
Persisting to that table requires a SQLAlchemy model, which only Hiruthik may
add (backend/app/models/collusion.py is currently an empty stub). Wiring that
write is follow-up work once the model lands.

Dataset location: reads from backend/data/generated/collusion_bids.json --
NOT the top-level data/generated/collusion_bids.json that
data/synthetic/generate_collusion.py canonically writes to. The two used to
be the same file at different relative depths (this file resolved a path via
parents[3], assuming a repo-root-sibling data/ dir), which worked locally but
silently broke in production: the Cloud Run image is built with `docker
build` run from inside backend/ (see .github/workflows/deploy-backend.yml),
so the build context never included the top-level data/ folder at all --
every POST /collusion/analyze call 500'd with FileNotFoundError in prod. Now
a real copy of the dataset lives inside backend/ so it ships in the image.
generate_collusion.py writes both copies on regeneration -- see its own
comment. If they ever drift, backend/data/... is the one actually served.
See docs/15_change_log.md, 2026-08-20 entry.

Signal weights (design decision, not specified in the ticket -- the ticket
only says "rule-weighted signal scoring", not exact weights, unlike Ghost PO's
docs-specified formula):
  - shared_ip_subnet   0.30 (binary: same /24)
  - shared_address     0.30 (binary: exact registration address match)
  - shared_bank_prefix 0.25 (binary: same bank_account_ref prefix)
  - bid_timing         0.25 (graded: 1.0 at 0s apart, 0.0 at >=120s apart, averaged across shared tender rounds)
  - price_clustering   0.20 (graded: 1.0 at identical price, 0.0 at >=3% apart, averaged across shared tender rounds)
  - price_rotation     0.20 (graded: only applied on top of an existing identity signal (shared bank/address/IP),
                              to avoid independents' incidental price alternation triggering a false signal --
                              rewards pairs that alternate "who bids lower" across >=3 shared rounds)
Combined score is capped at 1.0. Pairs scoring below EDGE_THRESHOLD get no
edge at all, so unrelated vendors never appear connected in the graph.
"""

from __future__ import annotations

import json
from datetime import datetime
from itertools import combinations
from pathlib import Path
from statistics import mean

import networkx as nx
from networkx.algorithms.community import louvain_communities

# parents[2] = the `backend/` directory itself (parents[0]=engines,
# [1]=app, [2]=backend) -- this must stay inside backend/ so it's included
# in the Docker build context (see docstring above for why the previous
# parents[3]/repo-root version broke in production).
BACKEND_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATASET_PATH = BACKEND_ROOT / "data" / "generated" / "collusion_bids.json"

WEIGHTS = {
    "shared_ip_subnet": 0.30,
    "shared_address": 0.30,
    "shared_bank_prefix": 0.25,
    "bid_timing": 0.25,
    "price_clustering": 0.20,
    "price_rotation": 0.20,
}
TIMING_THRESHOLD_SECONDS = 120
PRICE_THRESHOLD_PCT = 0.03
EDGE_THRESHOLD = 0.20
LOUVAIN_SEED = 42


def load_dataset(path: Path = DEFAULT_DATASET_PATH) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _bank_prefix(bank_account_ref: str) -> str:
    return bank_account_ref.rsplit("-", 1)[0]


def _ip_subnet(ip_address: str) -> str:
    return ".".join(ip_address.split(".")[:3])


def _score_pair(vendor_a: dict, vendor_b: dict, bids_by_tender_a: dict, bids_by_tender_b: dict) -> dict:
    """Score one vendor pair. Returns {score, signals: [signal_type, ...]}."""
    signals: list[str] = []
    score = 0.0

    if _ip_subnet(vendor_a["ip_address"]) == _ip_subnet(vendor_b["ip_address"]):
        score += WEIGHTS["shared_ip_subnet"]
        signals.append("shared_ip_subnet")

    if vendor_a["registration_address"] == vendor_b["registration_address"]:
        score += WEIGHTS["shared_address"]
        signals.append("shared_address")

    if _bank_prefix(vendor_a["bank_account_ref"]) == _bank_prefix(vendor_b["bank_account_ref"]):
        score += WEIGHTS["shared_bank_prefix"]
        signals.append("shared_bank_prefix")

    common_tenders = set(bids_by_tender_a) & set(bids_by_tender_b)
    has_identity_signal = bool(signals)

    if common_tenders:
        timing_scores = []
        price_scores = []
        lower_price_wins_a = 0
        for tender_id in common_tenders:
            bid_a, bid_b = bids_by_tender_a[tender_id], bids_by_tender_b[tender_id]
            delta_seconds = abs(
                (datetime.fromisoformat(bid_a["submitted_at"]) - datetime.fromisoformat(bid_b["submitted_at"])).total_seconds()
            )
            timing_scores.append(max(0.0, 1 - delta_seconds / TIMING_THRESHOLD_SECONDS))

            price_diff_pct = abs(bid_a["price"] - bid_b["price"]) / min(bid_a["price"], bid_b["price"])
            price_scores.append(max(0.0, 1 - price_diff_pct / PRICE_THRESHOLD_PCT))

            if bid_a["price"] < bid_b["price"]:
                lower_price_wins_a += 1

        avg_timing = mean(timing_scores)
        if avg_timing > 0:
            score += WEIGHTS["bid_timing"] * avg_timing
            signals.append("bid_timing")

        avg_price = mean(price_scores)
        if avg_price > 0:
            score += WEIGHTS["price_clustering"] * avg_price
            signals.append("price_clustering")

        # Rotation: only meaningful (and only scored) alongside an existing
        # identity signal, and only over enough rounds to show alternation.
        if has_identity_signal and len(common_tenders) >= 3:
            win_rate_a = lower_price_wins_a / len(common_tenders)
            if 0 < win_rate_a < 1:  # neither vendor wins every round -- alternation present
                rotation_score = 1 - abs(win_rate_a - 0.5) * 2
                if rotation_score > 0:
                    score += WEIGHTS["price_rotation"] * rotation_score
                    signals.append("price_rotation")

    return {"score": min(score, 1.0), "signals": signals}


def _bids_by_tender(bids: list[dict], vendor_id: str) -> dict:
    return {b["tender_id"]: b for b in bids if b["vendor_id"] == vendor_id}


def build_signal_graph(dataset: dict) -> nx.Graph:
    vendors = dataset["vendors"]
    bids = dataset["bids"]
    bids_by_vendor = {v["id"]: _bids_by_tender(bids, v["id"]) for v in vendors}

    graph = nx.Graph()
    for vendor in vendors:
        graph.add_node(vendor["id"], name=vendor["name"])

    for vendor_a, vendor_b in combinations(vendors, 2):
        result = _score_pair(vendor_a, vendor_b, bids_by_vendor[vendor_a["id"]], bids_by_vendor[vendor_b["id"]])
        if result["score"] >= EDGE_THRESHOLD:
            dominant_signal = max(result["signals"], key=lambda s: WEIGHTS[s])
            graph.add_edge(
                vendor_a["id"], vendor_b["id"],
                weight=result["score"], signal_type=dominant_signal, signals=result["signals"],
            )

    return graph


def analyze_collusion(dataset_path: Path = DEFAULT_DATASET_PATH) -> dict:
    """Returns {vendors: [...], clusters: [...], graph_edges: [...]} per the T-305 AC.

    `vendors` is every bidder in the dataset, clustered or not -- without it,
    the graph only ever renders the handful of vendors involved in a flagged
    pair, with no surrounding "sea of independents" for contrast. That made
    the whole feature read as opaque: a viewer has no way to tell a real
    detection (a few flagged pairs standing out against many clean vendors)
    from the engine just connecting whatever vendors happened to be passed in.
    """
    dataset = load_dataset(dataset_path)
    graph = build_signal_graph(dataset)

    communities = louvain_communities(graph, weight="weight", seed=LOUVAIN_SEED)
    # Only communities with >=2 members and at least one internal edge are
    # reported as clusters -- isolated/independent vendors (no edges) are left
    # unclustered, matching docs/11's graph-properties spec (independents
    # shouldn't visually cluster with anyone).
    clusters = []
    for cluster_id, community in enumerate(communities):
        if len(community) < 2:
            continue
        clusters.append({
            "cluster_id": cluster_id,
            "vendor_ids": sorted(community),
            "vendor_names": sorted(graph.nodes[v]["name"] for v in community),
        })

    graph_edges = [
        {
            "vendor_a_id": u,
            "vendor_a_name": graph.nodes[u]["name"],
            "vendor_b_id": v,
            "vendor_b_name": graph.nodes[v]["name"],
            "signal_type": data["signal_type"],
            "signals": data["signals"],
            "strength": round(data["weight"], 3),
        }
        for u, v, data in graph.edges(data=True)
    ]

    vendors = [{"id": v["id"], "name": v["name"]} for v in dataset["vendors"]]

    return {"vendors": vendors, "clusters": clusters, "graph_edges": graph_edges}


if __name__ == "__main__":
    result = analyze_collusion()
    print(f"[collusion_engine] {len(result['clusters'])} clusters, {len(result['graph_edges'])} edges")
    for cluster in result["clusters"]:
        print(f"  cluster {cluster['cluster_id']}: {cluster['vendor_names']}")
