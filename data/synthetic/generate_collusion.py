"""T-207: Synthetic collusion bid dataset for the Collusion Detection engine (T-305).

AC (docs/02_ticket_breakdown.md / docs/11_datasets.md §5): 15-20 vendors across 5
tender rounds, 2 visually-distinguishable colluding clusters plus a clean majority:

  - Cluster A (3 vendors): shared IP subnet, shared registration address (same
    building, units A/B/C), bid timing within 120 seconds of each other, prices
    within a 3% spread. The "obvious" case -- every signal type fires at once.
  - Cluster B (4 vendors): shared bank-account prefix, one registration address
    duplicated between two of the four, and a winning-bid rotation across the 5
    tender rounds (classic bid-rigging signature -- needs multiple rounds to be
    visible, unlike Cluster A which is visible in a single round).
  - 10 independent vendors: no shared signals with anyone, random bid timing,
    normal price distribution. Proves the detector isn't just flagging everyone.

Fixed at 10 independents (not the AC's 8-13 range) for the same reason the T-107
scripted POs aren't randomized: reproducible, easy to eyeball against the AC.

No `bids` table exists in the DB schema (docs/05_database_design.md) -- bids are
a synthetic input file the collusion engine reads directly, not a persisted
table. Only the derived pairwise `collusion_signals` the engine computes get
written to the DB.

Output: data/generated/collusion_bids.json
"""

import argparse
import json
import random
from datetime import datetime, timedelta

from common import DEMO_PROJECT_ID, GENERATED_DIR, load_etenders_value_multipliers, stable_id

TENDER_ROUNDS = 5
BASELINE_VALUE = 50000  # reference bid value before per-round/per-vendor variation

CLUSTER_A_VENDORS = ["AlphaBuilders", "AlphaCon", "AlfaWorks"]
CLUSTER_A_SUBNET = "192.168.1"
CLUSTER_A_ADDRESS = "42 Commerce Street, Units {unit}, Chennai, Tamil Nadu 600001"
CLUSTER_A_UNITS = ["A", "B", "C"]

CLUSTER_B_VENDORS = ["MetalWorks", "SteelStar", "IronCore", "AlloyCraft"]
CLUSTER_B_BANK_PREFIX = "HDFC-0042"
CLUSTER_B_SHARED_ADDRESS_VENDORS = {"MetalWorks", "SteelStar"}
CLUSTER_B_SHARED_ADDRESS = "18 Foundry Road, Ambattur, Chennai, Tamil Nadu 600053"
# Winning (lowest-price) vendor per round, cycling through all 4 members -- the
# rotation itself is the signal, so it's hand-sequenced rather than left to
# chance the way independent vendors' prices are.
CLUSTER_B_WINNER_ROTATION = ["MetalWorks", "SteelStar", "IronCore", "AlloyCraft", "MetalWorks"]

INDEPENDENT_VENDORS = [
    "Meridian Aggregates", "Chennai Cement Co", "TN Hardware Traders",
    "Coastal Construction Supplies", "Anna Nagar Builders", "OMR Infra Solutions",
    "Velachery Materials", "Guindy Steel Traders", "Porur Concrete Works",
    "Adyar Construction Co",
]

TENDER_DATES = [
    datetime(2026, 5, 4, 10, 0), datetime(2026, 5, 18, 10, 0), datetime(2026, 6, 1, 10, 0),
    datetime(2026, 6, 15, 10, 0), datetime(2026, 6, 29, 10, 0),
]


def _stable_bank_ref(name: str, prefix: str) -> str:
    return f"{prefix}-{stable_id('bank-suffix', name)[:4].upper()}"


def _unique_bank_ref(name: str, unique_index: int) -> str:
    """Per-vendor bank ref whose *prefix* (bank name) is unique to this vendor --
    used for Cluster A (bank isn't one of their planted signals) and independents
    (must not accidentally collide with each other or with any cluster's shared
    prefix). `unique_index` is the vendor's position in a fixed, non-Cluster-B
    ordering -- sequential, not hash-derived, so uniqueness is guaranteed
    rather than merely low-probability (a hashed 2-digit tag still collided
    once in testing: 13 vendors into a 4-bank x 90-tag space is enough for
    a real, if infrequent, birthday-problem collision).
    """
    bank = random.Random(name).choice(["ICICI", "AXIS", "SBI", "HDFC"])
    return _stable_bank_ref(name, f"{bank}{unique_index:02d}")


def _stable_ip(name: str) -> str:
    h = int(stable_id("ip", name)[:8], 16)
    return f"{100 + h % 100}.{h % 256}.{(h // 256) % 256}.{(h // 65536) % 256}"


def _stable_street_number(name: str, salt: str) -> int:
    return 1 + int(stable_id(salt, name)[:6], 16) % 400


def _stable_pincode_suffix(name: str) -> str:
    return f"{int(stable_id('pin', name)[:4], 16) % 100:02d}"


def _build_vendors() -> list[dict]:
    vendors = []

    for i, name in enumerate(CLUSTER_A_VENDORS):
        vendors.append({
            "id": stable_id("collusion_vendor", name),
            "name": name,
            "registration_address": CLUSTER_A_ADDRESS.format(unit=CLUSTER_A_UNITS[i]),
            # Bank is deliberately NOT a shared signal for Cluster A (their
            # planted signals are IP subnet + address + timing + price only).
            "bank_account_ref": _unique_bank_ref(name, i),
            "ip_address": f"{CLUSTER_A_SUBNET}.{11 + i}",
            "cluster": "cluster_a",
        })

    for name in CLUSTER_B_VENDORS:
        address = CLUSTER_B_SHARED_ADDRESS if name in CLUSTER_B_SHARED_ADDRESS_VENDORS else (
            f"{_stable_street_number(name, 'address-num')} Industrial Layout, Chennai, Tamil Nadu 6000{_stable_pincode_suffix(name)}"
        )
        vendors.append({
            "id": stable_id("collusion_vendor", name),
            "name": name,
            "registration_address": address,
            "bank_account_ref": _stable_bank_ref(name, CLUSTER_B_BANK_PREFIX),
            "ip_address": _stable_ip(name),
            "cluster": "cluster_b",
        })

    for i, name in enumerate(INDEPENDENT_VENDORS):
        vendors.append({
            "id": stable_id("collusion_vendor", name),
            "name": name,
            "registration_address": f"{_stable_street_number(name, 'address-num')} {name.split()[0]} Road, Chennai, Tamil Nadu 6000{_stable_pincode_suffix(name)}",
            # Offset past Cluster A's indices (0-2) so the two groups never share a unique_index.
            "bank_account_ref": _unique_bank_ref(name, len(CLUSTER_A_VENDORS) + i),
            "ip_address": _stable_ip(name),
            "cluster": "independent",
        })

    return vendors


def _build_tenders() -> list[dict]:
    return [
        {
            "id": stable_id("collusion_tender", f"round-{i + 1}"),
            "project_id": DEMO_PROJECT_ID,
            "name": f"Tender Round {i + 1}",
            "round": i + 1,
            "status": "awarded",
            "created_at": TENDER_DATES[i].isoformat(),
        }
        for i in range(TENDER_ROUNDS)
    ]


def _build_bids(vendors: list[dict], tenders: list[dict], rng: random.Random) -> list[dict]:
    multipliers = load_etenders_value_multipliers()
    vendors_by_name = {v["name"]: v for v in vendors}
    bids = []

    for round_idx, tender in enumerate(tenders):
        tender_baseline = BASELINE_VALUE * rng.choice(multipliers)
        tender_baseline = min(max(tender_baseline, BASELINE_VALUE * 0.6), BASELINE_VALUE * 1.6)

        # Cluster A: all 3 bid within 120s of a shared moment, prices within 3%.
        base_dt = datetime.fromisoformat(tender["created_at"])
        for name in CLUSTER_A_VENDORS:
            vendor = vendors_by_name[name]
            offset_seconds = rng.randint(-55, 55)  # keeps max pairwise spread under 120s
            price_pct = rng.uniform(-0.012, 0.012)  # keeps max pairwise spread under 3%
            bids.append(_make_bid(vendor, tender, tender_baseline * (1 + price_pct),
                                   base_dt + timedelta(seconds=offset_seconds)))

        # Cluster B: winner rotates per CLUSTER_B_WINNER_ROTATION, no timing/price
        # clustering (that's not their signal -- bank prefix + shared address +
        # rotation is).
        winner = CLUSTER_B_WINNER_ROTATION[round_idx]
        for name in CLUSTER_B_VENDORS:
            vendor = vendors_by_name[name]
            price = tender_baseline * (0.90 if name == winner else rng.uniform(0.98, 1.15))
            submitted_at = base_dt + timedelta(hours=rng.randint(1, 8), minutes=rng.randint(0, 59))
            bids.append(_make_bid(vendor, tender, price, submitted_at))

        # Independents: fully random price and timing, no shared anything.
        for name in INDEPENDENT_VENDORS:
            vendor = vendors_by_name[name]
            price = tender_baseline * rng.uniform(0.85, 1.20)
            submitted_at = base_dt + timedelta(hours=rng.randint(0, 23), minutes=rng.randint(0, 59))
            bids.append(_make_bid(vendor, tender, price, submitted_at))

    return bids


def _make_bid(vendor: dict, tender: dict, price: float, submitted_at: datetime) -> dict:
    return {
        "id": stable_id("collusion_bid", vendor["name"], tender["name"]),
        "tender_id": tender["id"],
        "vendor_id": vendor["id"],
        "price": round(price, 2),
        "submitted_at": submitted_at.isoformat(),
        "ip_address": vendor["ip_address"],
    }


def generate_collusion(seed: int = 42) -> tuple[list[dict], list[dict], list[dict]]:
    rng = random.Random(seed)
    vendors = _build_vendors()
    tenders = _build_tenders()
    bids = _build_bids(vendors, tenders, rng)
    return vendors, tenders, bids


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    vendors, tenders, bids = generate_collusion(seed=args.seed)
    payload = {"vendors": vendors, "tenders": tenders, "bids": bids}

    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    with open(GENERATED_DIR / "collusion_bids.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    # backend/app/engines/collusion_engine.py reads its own copy inside
    # backend/ (not this top-level data/ dir) so the dataset actually ships
    # in the Docker build context -- see that engine's module docstring and
    # docs/15_change_log.md's 2026-08-20 entry for the production outage
    # this caused when the two copies existed only in one place. Written
    # here so regenerating the dataset can never let them drift again.
    backend_copy_dir = GENERATED_DIR.parent.parent / "backend" / "data" / "generated"
    backend_copy_dir.mkdir(parents=True, exist_ok=True)
    with open(backend_copy_dir / "collusion_bids.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    print(f"[collusion] wrote {len(vendors)} vendors, {len(tenders)} tenders, "
          f"{len(bids)} bids to {GENERATED_DIR} and {backend_copy_dir}")

    assert 15 <= len(vendors) <= 20, "AC requires 15-20 vendors"
    assert sum(1 for v in vendors if v["cluster"] == "cluster_a") == 3, "AC requires 3 Cluster A vendors"
    assert sum(1 for v in vendors if v["cluster"] == "cluster_b") == 4, "AC requires 4 Cluster B vendors"
    assert len(tenders) == 5, "AC requires 5 tender rounds"

    # Cluster A: timing + price spread checks, per round.
    for tender in tenders:
        a_bids = [b for b in bids if b["vendor_id"] in
                  {v["id"] for v in vendors if v["cluster"] == "cluster_a"} and b["tender_id"] == tender["id"]]
        times = [datetime.fromisoformat(b["submitted_at"]) for b in a_bids]
        assert (max(times) - min(times)).total_seconds() <= 120, "Cluster A timing spread must be <=120s"
        prices = [b["price"] for b in a_bids]
        assert (max(prices) - min(prices)) / min(prices) <= 0.03, "Cluster A price spread must be <=3%"

    # Cluster B: rotation + shared-signal checks.
    b_vendors = [v for v in vendors if v["cluster"] == "cluster_b"]
    bank_prefixes = {v["bank_account_ref"].rsplit("-", 1)[0] for v in b_vendors}
    assert len(bank_prefixes) == 1, "Cluster B must share one bank prefix"
    shared_addr_vendors = [v for v in b_vendors if v["name"] in CLUSTER_B_SHARED_ADDRESS_VENDORS]
    assert len({v["registration_address"] for v in shared_addr_vendors}) == 1, \
        "MetalWorks/SteelStar must share an exact address"
    assert set(CLUSTER_B_WINNER_ROTATION) == set(CLUSTER_B_VENDORS), \
        "Cluster B rotation must cover all 4 members across the 5 rounds"

    # No inter-cluster / independent signal leakage.
    a_addresses = {v["registration_address"] for v in vendors if v["cluster"] == "cluster_a"}
    a_subnets = {".".join(v["ip_address"].split(".")[:3]) for v in vendors if v["cluster"] == "cluster_a"}
    others = [v for v in vendors if v["cluster"] != "cluster_a"]
    assert not any(v["registration_address"] in a_addresses for v in others), "Cluster A address leaked"
    assert not any(".".join(v["ip_address"].split(".")[:3]) in a_subnets for v in others), "Cluster A subnet leaked"

    # No two vendors outside Cluster B should ever share a bank-account
    # prefix -- a real bug once caught the collusion engine off guard: with
    # only 4 bank names shared across 10+ vendors, pigeonhole collisions were
    # near-guaranteed and bridged Cluster A to random independents.
    non_b_vendors = [v for v in vendors if v["cluster"] != "cluster_b"]
    non_b_prefixes = [v["bank_account_ref"].rsplit("-", 1)[0] for v in non_b_vendors]
    assert len(non_b_prefixes) == len(set(non_b_prefixes)), \
        "Every non-Cluster-B vendor must have a unique bank prefix (no incidental collisions)"
    assert not (set(non_b_prefixes) & bank_prefixes), "A non-Cluster-B vendor collided with Cluster B's shared prefix"

    print("[collusion] all AC checks passed")


if __name__ == "__main__":
    main()
