# Meridian — Dataset Design
## Engineering Handbook · Part 11

---

## 1. SAMPLE CONTRACTS

### Contract 1: "BuildCorp Vendor Agreement"
**Purpose:** Primary demo contract. Contains all 6 risk categories.

| Clause | Section | Category | Planted Risk | Risk Tier |
|--------|---------|----------|-------------|-----------|
| Liability | 4.2 | liability | Uncapped liability for defects | High |
| Payment | 5.1 | payment_terms | Net-15 (aggressive) | Medium |
| Delivery | 6.3 | delivery_obligations | "Timely manner as agreed" (vague) | High |
| Termination | 7.1 | termination | Missing termination clause | High |
| Force Majeure | 8.1 | force_majeure | Standard FM clause | Low |
| IP | 9.2 | ip_confidentiality | Standard NDA | Low |
| Warranty | 10.1 | delivery_obligations | 6-month warranty (short) | Medium |

**Expected overall score:** ~72 (3 high × 3 + 2 medium × 1 = 11 → normalized to 0-100)

### Contract 2: "SteelPro Supply Contract"
**Purpose:** Moderate risk. Used for vendor comparison against BuildCorp.

| Clause | Section | Planted Risk | Risk Tier |
|--------|---------|-------------|-----------|
| Liability | 3.1 | Capped at 2× contract value | Low |
| Payment | 4.2 | Net-30 (standard) | Low |
| Delivery | 5.1 | Specific dates, penalty for late | Low |
| Price escalation | 6.1 | Uncapped price escalation clause | High |
| Warranty | 7.1 | Standard 12-month | Low |

**Expected overall score:** ~28

### Contract 3: "ConMat Materials Agreement"
**Purpose:** Low-risk baseline. Shows the system doesn't cry wolf.

All clauses standard/low risk. **Expected overall score:** ~12

### Contract 4: "QuickBuild Emergency Services"
**Purpose:** Negotiation simulator target. Has the "15 days" clause that contradicts vendor's "30 days" claim.

Key clause for negotiation sim: Section 4.2 — "Payment within 15 calendar days of delivery acceptance."

### File Format
- Generate as real PDFs with proper formatting (headings, numbered sections)
- Use a PDF generation script (ReportLab or similar)
- Store in `data/sample_contracts/`

---

## 2. PURCHASE ORDERS

### Dataset: 25 POs across 5 vendors

```python
PURCHASE_ORDERS = [
    # High-risk POs (linked to BuildCorp)
    {"po_id": "PO-214", "vendor": "BuildCorp", "value": 45000, "category": "construction",
     "expected_delivery": "2026-07-20", "status": "open",
     "risk_narrative": "Vendor has late delivery pattern + flagged contract"},
    {"po_id": "PO-218", "vendor": "BuildCorp", "value": 62000, "category": "construction",
     "expected_delivery": "2026-07-25", "status": "open"},
    {"po_id": "PO-221", "vendor": "BuildCorp", "value": 18000, "category": "materials",
     "expected_delivery": "2026-07-18", "status": "open"},

    # Medium-risk POs (SteelPro — price volatility)
    {"po_id": "PO-189", "vendor": "SteelPro", "value": 28000, "category": "steel",
     "expected_delivery": "2026-07-22"},
    {"po_id": "PO-195", "vendor": "SteelPro", "value": 35000, "category": "steel",
     "expected_delivery": "2026-07-28"},

    # Low-risk POs (ConMat, QuickBuild, ReliaCorp)
    # ... 15-20 additional POs with normal profiles
]
```

### Expected Ghost PO Scores (after engine runs)

| PO | Vendor | Expected Score | Primary Signal |
|----|--------|---------------|----------------|
| PO-214 | BuildCorp | ~82 | Late delivery (34%) + contract risk boost |
| PO-218 | BuildCorp | ~75 | Late delivery + large order deviation |
| PO-189 | SteelPro | ~64 | Price volatility (22% above avg) |
| PO-221 | BuildCorp | ~58 | Late delivery (moderate value) |
| PO-195 | SteelPro | ~45 | Price volatility (moderate) |
| PO-156 | ConMat | ~31 | Minor timing flag |

---

## 3. VENDOR HISTORY

### 5 Vendors with distinct profiles

```python
VENDORS = {
    "BuildCorp": {
        "late_delivery_rate": 0.34,
        "dispute_count": 4,
        "avg_order_value": 42000,
        "price_volatility_index": 0.12,
        "narrative": "Unreliable but cheap. Highest risk."
    },
    "SteelPro": {
        "late_delivery_rate": 0.08,
        "dispute_count": 1,
        "avg_order_value": 31000,
        "price_volatility_index": 0.28,  # High volatility
        "narrative": "Reliable delivery but volatile pricing."
    },
    "ConMat": {
        "late_delivery_rate": 0.05,
        "dispute_count": 0,
        "avg_order_value": 15000,
        "price_volatility_index": 0.06,
        "narrative": "Reliable, small-scale. Low risk baseline."
    },
    "QuickBuild": {
        "late_delivery_rate": 0.15,
        "dispute_count": 2,
        "avg_order_value": 55000,
        "price_volatility_index": 0.10,
        "narrative": "Medium risk. Negotiation sim target."
    },
    "ReliaCorp": {
        "late_delivery_rate": 0.03,
        "dispute_count": 0,
        "avg_order_value": 38000,
        "price_volatility_index": 0.04,
        "narrative": "Best overall. Demo benchmark."
    }
}
```

---

## 4. INVOICES

15–20 invoices linked to POs. Include:
- 3 unmatched invoices (amount doesn't match PO value) for BuildCorp
- 2 late-submitted invoices for SteelPro
- Rest: clean, matched

---

## 5. COLLUSION BID DATASET

### Design: 15–20 vendors, 2 clear clusters, 5 tender rounds

**Cluster A (3 vendors):** Share IP subnet, similar registration addresses (same building), bid timing within 2 minutes of each other, prices within 3% spread.

**Cluster B (4 vendors):** Share bank account prefix, one registration address appears twice, price patterns show rotation (vendor A wins round 1, B wins round 2, etc.).

**Independent vendors (8–13):** No shared signals. Random bid timing. Normal price distribution.

```python
COLLUSION_DATA = {
    "cluster_a": {
        "vendors": ["AlphaBuilders", "AlphaCon", "AlfaWorks"],
        "shared_signals": [
            {"type": "ip", "detail": "All bids from 192.168.1.0/24 subnet"},
            {"type": "address", "detail": "All registered at 42 Commerce St, units A/B/C"},
            {"type": "timing", "detail": "Bids submitted within 120 seconds"},
            {"type": "price_pattern", "detail": "Prices within 3% spread across 5 tenders"}
        ]
    },
    "cluster_b": {
        "vendors": ["MetalWorks", "SteelStar", "IronCore", "AlloyCraft"],
        "shared_signals": [
            {"type": "bank", "detail": "Bank accounts share prefix HDFC-0042"},
            {"type": "address", "detail": "MetalWorks and SteelStar share address"},
            {"type": "price_pattern", "detail": "Winning bid rotates among members"}
        ]
    }
}
```

### Graph Properties
- Cluster A: tight cluster (3 nodes, 3 edges, high strength)
- Cluster B: looser cluster (4 nodes, 4-5 edges, moderate strength)
- Inter-cluster edges: 0 (clean separation for demo clarity)
- Force-directed layout should naturally separate the two clusters

---

## 6. GROUND TRUTH + EVALUATION

### Clause Risk Ground Truth
For each sample contract, a manifest file documents the "correct" classification:

```json
// data/ground_truth/buildcorp_agreement.json
{
  "contract_id": "buildcorp_agreement",
  "expected_clauses": [
    {"section": "4.2", "expected_category": "liability", "expected_tier": "high"},
    {"section": "5.1", "expected_category": "payment_terms", "expected_tier": "medium"},
    {"section": "6.3", "expected_category": "delivery_obligations", "expected_tier": "high"}
  ]
}
```

### Evaluation Script (planned, not written)
```python
# scripts/evaluate_accuracy.py
def evaluate_contract(contract_id):
    """Compare LLM classifications against ground truth."""
    ground_truth = load_ground_truth(contract_id)
    actual = fetch_clauses(contract_id)

    results = {
        "category_accuracy": 0,
        "tier_accuracy": 0,
        "misclassifications": []
    }

    for expected in ground_truth["expected_clauses"]:
        actual_clause = find_by_section(actual, expected["section"])
        if actual_clause.category == expected["expected_category"]:
            results["category_accuracy"] += 1
        if actual_clause.risk_tier == expected["expected_tier"]:
            results["tier_accuracy"] += 1
        else:
            results["misclassifications"].append({...})

    return results
```

### Benchmark Distributions

| Metric | Target | Acceptable |
|--------|--------|------------|
| Category accuracy | >90% | >80% |
| Risk tier accuracy | >85% | >75% |
| Consistency (3 runs same clause) | >95% same tier | >85% |
| Ghost PO ranking stability | Top 3 POs consistent | Top 5 consistent |
| Vendor ranking stability | Same winner | Same top 2 |

---

## 7. SYNTHETIC DATA GENERATION

### Generator Script (planned; run the separate `data/synthetic/generate_*.py` scripts instead)

```python
"""
Master data generation script.
Usage: python generate_all.py --output-dir data/generated/ --seed 42

Generates:
- 4 sample contract PDFs
- 25 purchase orders
- 5 vendors with history
- 20 invoices
- Collusion bid dataset (15-20 vendors, 5 tenders)
- Ground truth manifests

All IDs are deterministic (UUID5 from seed) for reproducibility.
"""

def main():
    generate_contracts()      # → data/sample_contracts/*.pdf
    generate_vendors()        # → data/generated/vendors.json
    generate_pos()            # → data/generated/purchase_orders.json
    generate_invoices()       # → data/generated/invoices.json
    generate_vendor_history() # → data/generated/vendor_history.json
    generate_collusion()      # → data/generated/collusion_bids.json
    generate_ground_truth()   # → data/ground_truth/*.json
    generate_seed_sql()       # → data/generated/seed.sql
```

### Seeding into Database
```python
# scripts/seed_database.py
"""Load generated data into PostgreSQL. Idempotent — uses UPSERT."""

async def seed():
    await upsert_vendors(load_json("vendors.json"))
    await upsert_purchase_orders(load_json("purchase_orders.json"))
    await upsert_vendor_history(load_json("vendor_history.json"))
    await upsert_invoices(load_json("invoices.json"))
    # Contracts are seeded via demo_reset.py (includes pre-scored clauses)
```
