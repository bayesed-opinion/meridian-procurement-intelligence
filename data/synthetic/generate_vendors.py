"""T-107 (part 1/2): 5 vendors with distinct, demo-scripted risk profiles.

Profiles and exact numbers are fixed per docs/11_datasets.md — they're demo-
critical: BuildCorp/SteelPro's expected Ghost PO scores, QuickBuild's role as
the negotiation-sim target, and ReliaCorp/ConMat as the "system doesn't cry
wolf" low-risk baseline are all pre-designed around these specific figures.
Don't randomize these; downstream tickets (T-119 invoices, T-201 Ghost PO,
sample contracts) are written to match them.

Outputs: data/generated/vendors.json, data/generated/vendor_history.json
"""

import json
import zlib

from common import DEMO_PROJECT_ID, GENERATED_DIR, stable_id

VENDOR_PROFILES = [
    {
        "name": "BuildCorp",
        "category": "construction",
        "registration_address": "14 Industrial Estate Road, Chennai, Tamil Nadu 600058",
        "bank_account_ref": "HDFC-1123-BC",
        "late_delivery_rate": 0.34,
        "dispute_count": 4,
        "avg_order_value": 42000,
        "price_volatility_index": 0.12,
        "narrative": "Unreliable but cheap. Highest risk.",
    },
    {
        "name": "SteelPro",
        "category": "steel",
        "registration_address": "22 Foundry Lane, Ambattur Industrial Estate, Chennai 600058",
        "bank_account_ref": "ICICI-2245-SP",
        "late_delivery_rate": 0.08,
        "dispute_count": 1,
        "avg_order_value": 31000,
        "price_volatility_index": 0.28,
        "narrative": "Reliable delivery but volatile pricing.",
    },
    {
        "name": "ConMat",
        "category": "materials",
        "registration_address": "7 Materials Market Road, Guindy, Chennai 600032",
        "bank_account_ref": "SBI-3367-CM",
        "late_delivery_rate": 0.05,
        "dispute_count": 0,
        "avg_order_value": 15000,
        "price_volatility_index": 0.06,
        "narrative": "Reliable, small-scale. Low risk baseline.",
    },
    {
        "name": "QuickBuild",
        "category": "construction",
        "registration_address": "3 Emergency Services Plaza, T. Nagar, Chennai 600017",
        "bank_account_ref": "AXIS-4489-QB",
        "late_delivery_rate": 0.15,
        "dispute_count": 2,
        "avg_order_value": 55000,
        "price_volatility_index": 0.10,
        "narrative": "Medium risk. Negotiation sim target.",
    },
    {
        "name": "ReliaCorp",
        "category": "construction",
        "registration_address": "51 Anna Salai, Chennai, Tamil Nadu 600002",
        "bank_account_ref": "HDFC-5512-RC",
        "late_delivery_rate": 0.03,
        "dispute_count": 0,
        "avg_order_value": 38000,
        "price_volatility_index": 0.04,
        "narrative": "Best overall. Demo benchmark.",
    },
]


def generate_vendors() -> tuple[list[dict], list[dict]]:
    vendors = []
    vendor_history = []
    for profile in VENDOR_PROFILES:
        vendor_id = stable_id("vendor", profile["name"])
        vendors.append(
            {
                "id": vendor_id,
                "name": profile["name"],
                "registration_address": profile["registration_address"],
                "bank_account_ref": profile["bank_account_ref"],
                "contact_info": {
                    "email": f"contact@{profile['name'].lower()}.example.com",
                    "phone": "+91-44-2200-" + str(1000 + zlib.crc32(profile["name"].encode()) % 9000),
                },
            }
        )
        vendor_history.append(
            {
                "id": stable_id("vendor_history", profile["name"]),
                "vendor_id": vendor_id,
                "category": profile["category"],
                "late_delivery_rate": profile["late_delivery_rate"],
                "dispute_count": profile["dispute_count"],
                "avg_order_value": profile["avg_order_value"],
                "price_volatility_index": profile["price_volatility_index"],
                "narrative": profile["narrative"],
            }
        )
    return vendors, vendor_history


def main() -> None:
    vendors, vendor_history = generate_vendors()
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    with open(GENERATED_DIR / "vendors.json", "w", encoding="utf-8") as f:
        json.dump(vendors, f, indent=2)
    with open(GENERATED_DIR / "vendor_history.json", "w", encoding="utf-8") as f:
        json.dump(vendor_history, f, indent=2)
    print(f"[vendors] wrote {len(vendors)} vendors, {len(vendor_history)} vendor_history rows to {GENERATED_DIR}")
    print(f"[vendors] demo project id: {DEMO_PROJECT_ID}")


if __name__ == "__main__":
    main()
