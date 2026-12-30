"""T-119: Invoice synthetic dataset for the Invoice Reconciliation engine (T-120).

AC (docs/02_ticket_breakdown.md): 15-20 invoices linked to POs from T-107.
  - 3 BuildCorp invoices with amount > po_value by >15% (unmatched/overage)
  - 2 SteelPro invoices with submitted_at > 30 days after expected_delivery_date (late)
  - Rest clean and matched
  - All invoices have a `payment_terms` field (for T-120's terms-mismatch check)

The 3 BuildCorp POs (PO-214/218/221) and 2 SteelPro POs (PO-189/195) are exactly
the demo-scripted anomalous POs from generate_pos.py, so those are used directly
for the anomalous invoices. Clean invoices are drawn from the remaining POs
(reads data/generated/purchase_orders.json rather than regenerating PO data).

Output: data/generated/invoices.json
"""

import argparse
import json
import random
from datetime import date, timedelta

from common import GENERATED_DIR, stable_id

# Standard payment terms per vendor (used by T-120 to detect terms mismatches
# against the contract's payment clause).
PAYMENT_TERMS_BY_VENDOR_NAME = {
    "BuildCorp": "Net 45",
    "SteelPro": "Net 30",
    "ConMat": "Net 15",
    "QuickBuild": "Net 30",
    "ReliaCorp": "Net 30",
}

# PO numbers to build overage invoices for (>15% above po.value). Matches the
# 3 demo-scripted BuildCorp POs.
BUILDCORP_OVERAGE_POS = ["PO-214", "PO-218", "PO-221"]
OVERAGE_MULTIPLIERS = [1.22, 1.18, 1.31]  # each >15%, distinct so it doesn't look templated

# PO numbers to build late-submission invoices for (>30 days after expected
# delivery). Matches the 2 demo-scripted SteelPro POs.
STEELPRO_LATE_POS = ["PO-189", "PO-195"]
LATE_SUBMISSION_DAYS = [38, 45]  # both >30 days

# PO numbers to build clean, matched, on-time invoices for — spans all 5
# vendors, mix of delivered and open POs.
CLEAN_POS = [
    "PO-156",  # ConMat, scripted
    "PO-300",  # BuildCorp, delivered
    "PO-302",  # SteelPro, open
    "PO-305",  # ConMat, delivered
    "PO-307",  # ConMat, delivered
    "PO-308",  # ConMat, delivered
    "PO-309",  # QuickBuild, open
    "PO-313",  # QuickBuild, delivered
    "PO-314",  # ReliaCorp, delivered
    "PO-316",  # ReliaCorp, delivered
]


def _load_pos_by_number() -> dict:
    with open(GENERATED_DIR / "purchase_orders.json", encoding="utf-8") as f:
        pos = json.load(f)
    return {po["po_number"]: po for po in pos}


def _load_vendor_names_by_id() -> dict:
    with open(GENERATED_DIR / "vendors.json", encoding="utf-8") as f:
        vendors = json.load(f)
    return {v["id"]: v["name"] for v in vendors}


def _make_invoice(po: dict, vendor_name: str, amount: float, submitted_at: date, matched: bool) -> dict:
    return {
        "id": stable_id("invoice", po["po_number"]),
        "invoice_number": f"INV-{po['po_number'].split('-')[1]}",
        "po_id": po["id"],
        "vendor_id": po["vendor_id"],
        "amount": round(amount, 2),
        "po_value": po["value"],
        "submitted_at": submitted_at.isoformat(),
        "expected_delivery_date": po["expected_delivery_date"],
        "payment_terms": PAYMENT_TERMS_BY_VENDOR_NAME[vendor_name],
        "matched": matched,
        "reconciled": False,
    }


def generate_invoices(seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    pos_by_number = _load_pos_by_number()
    vendor_names_by_id = _load_vendor_names_by_id()
    invoices = []

    for po_number, multiplier in zip(BUILDCORP_OVERAGE_POS, OVERAGE_MULTIPLIERS, strict=False):
        po = pos_by_number[po_number]
        vendor_name = vendor_names_by_id[po["vendor_id"]]
        submitted_at = date.fromisoformat(po["expected_delivery_date"]) + timedelta(days=rng.randint(0, 5))
        invoices.append(_make_invoice(po, vendor_name, po["value"] * multiplier, submitted_at, matched=False))

    for po_number, late_days in zip(STEELPRO_LATE_POS, LATE_SUBMISSION_DAYS, strict=False):
        po = pos_by_number[po_number]
        vendor_name = vendor_names_by_id[po["vendor_id"]]
        submitted_at = date.fromisoformat(po["expected_delivery_date"]) + timedelta(days=late_days)
        invoices.append(_make_invoice(po, vendor_name, po["value"], submitted_at, matched=False))

    for po_number in CLEAN_POS:
        po = pos_by_number[po_number]
        vendor_name = vendor_names_by_id[po["vendor_id"]]
        submitted_at = date.fromisoformat(po["expected_delivery_date"]) + timedelta(days=rng.randint(-3, 10))
        invoices.append(_make_invoice(po, vendor_name, po["value"], submitted_at, matched=True))

    return invoices


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    invoices = generate_invoices(seed=args.seed)

    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    with open(GENERATED_DIR / "invoices.json", "w", encoding="utf-8") as f:
        json.dump(invoices, f, indent=2)

    print(f"[invoices] wrote {len(invoices)} invoices to {GENERATED_DIR}")
    assert 15 <= len(invoices) <= 20, "AC requires 15-20 invoices"

    buildcorp_overage = [
        inv for inv in invoices
        if inv["amount"] > inv["po_value"] * 1.15
    ]
    assert len(buildcorp_overage) == 3, "AC requires exactly 3 BuildCorp overage invoices"

    steelpro_late = [
        inv for inv in invoices
        if date.fromisoformat(inv["submitted_at"]) - date.fromisoformat(inv["expected_delivery_date"]) > timedelta(days=30)
    ]
    assert len(steelpro_late) == 2, "AC requires exactly 2 SteelPro late invoices"

    assert all("payment_terms" in inv for inv in invoices), "AC requires payment_terms on every invoice"


if __name__ == "__main__":
    main()
