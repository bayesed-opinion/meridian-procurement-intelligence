"""
One-time download + cache of real-world public data used to ground Meridian's
synthetic PO/contract/vendor distributions (T-107/T-119/T-120). See CLAUDE.md
for the decision record: we don't use pure random synthetic data — real public
data grounds distribution *shape*, the LLM only does stylistic phrasing, never
invents numbers.

Usage:
    python fetch_real_data.py                # use cache if present, else fetch
    python fetch_real_data.py --force         # re-fetch live sources and overwrite cache

Output: data/synthetic/real_anchors/
    etenders_construction.csv   Ireland eTenders "Works" category contracts —
                                 real award-value distribution shape (skew,
                                 spread) for grounding PO/contract values.
    cpwd_price_index.csv        CPWD Clause 10CA All-India Price Index anchor
                                 points for cement/steel/diesel — real month-
                                 over-month swings for price_volatility_index.
    aecord_material_prices.json Current India material unit prices by city
                                 (cement, TMT steel) for realistic PO line items.

Demo-day reliability: every function here is cache-first. If a live source is
unreachable, we fall back to the snapshot already committed in real_anchors/
and warn instead of failing. Nothing downstream (generate_pos.py etc.) should
ever require live internet access.

Sources NOT automated here (documented, not silently skipped):
  - GPPD (Global Contract-level Public Procurement Dataset, Mendeley): country
    files are multi-GB and require manual selection — reference only, not
    fetched. See https://data.mendeley.com/datasets/fwzpywbhgw
  - Kaggle "Procurement KPI Analysis Dataset" / SCMS Supply Chain Shipment
    Pricing Data: require a Kaggle account + API token (~/.kaggle/kaggle.json).
    If present, `fetch_kaggle_datasets()` uses the `kaggle` CLI; otherwise it
    skips with a clear message. Not required for the demo-critical path.
  - CPWD Clause 10CA has no direct CSV/API — only PDF circulars. We could only
    verify a base-month (Oct 2012) and latest-published (Dec 2025) anchor
    point per material via nsrcivil.in's compiled figures, not a full monthly
    time series. `cpwd_price_index.csv` therefore ships as a small, honestly-
    sourced anchor table (2 real points per material), not a fabricated
    monthly series. If a fuller series is needed later, it requires manually
    working through CPWD circular PDFs — flag to the team before assuming
    more granularity exists.
"""

import argparse
import csv
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

OUTPUT_DIR = Path(__file__).parent / "real_anchors"

ETENDERS_PACKAGE_API = (
    "https://data.gov.ie/api/3/action/package_show?id=contract-notices-published-on-etenders"
)
BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) MeridianDataFetch/1.0"

ETENDERS_COLUMNS = [
    "Tender ID",
    "Contracting Authority",
    "Tender/Contract Name",
    "Main Cpv Code Description",
    "Notice Published Date / Contract Created Date",
    "Sum of Notice Estimated Value (€)",
    "Sum of Contract Duration (Months)",
    "Sum of Awarded Value (€)",
    "Sum of No of Bids Received",
    "Awarded Suppliers",
]

# CPWD Clause 10CA All-India Price Index (AIPI). Base month Oct-2012 = index
# baseline; Dec-2025 is the latest published circular figure available at
# fetch time. Real, verified, but sparse — see module docstring.
CPWD_PRICE_INDEX_ANCHORS = [
    {
        "date": "2012-10-01",
        "material": "cement_opc",
        "price_inr_per_tonne": 3978.0,
        "aipi": 100.00,
    },
    {
        "date": "2012-10-01",
        "material": "cement_ppc",
        "price_inr_per_tonne": 3711.0,
        "aipi": 100.00,
    },
    {
        "date": "2012-10-01",
        "material": "tmt_fe500_12mm",
        "price_inr_per_tonne": 45133.0,
        "aipi": 100.00,
    },
    {
        "date": "2012-10-01",
        "material": "structural_steel",
        "price_inr_per_tonne": 41529.0,
        "aipi": 100.00,
    },
    {
        "date": "2012-10-01",
        "material": "diesel_pol",
        "price_inr_per_litre": 46.95,
        "aipi": 100.00,
    },
    {
        "date": "2025-12-01",
        "material": "cement_opc",
        "price_inr_per_tonne": 4915.25,
        "aipi": 123.56,
    },
    {
        "date": "2025-12-01",
        "material": "cement_ppc",
        "price_inr_per_tonne": 4237.29,
        "aipi": 114.18,
    },
    {
        "date": "2025-12-01",
        "material": "tmt_fe500_12mm",
        "price_inr_per_tonne": 45760.0,
        "aipi": 101.39,
    },
    {
        "date": "2025-12-01",
        "material": "structural_steel",
        "price_inr_per_tonne": 48410.0,
        "aipi": 116.57,
    },
    {
        "date": "2025-12-01",
        "material": "diesel_pol",
        "price_inr_per_litre": 87.62,
        "aipi": 186.62,
    },
]

# AECORD Construction Cost Index 2026 — current India material unit prices,
# averaged across 10 cities (Mumbai, Delhi NCR, Bangalore, Chennai, Pune,
# Hyderabad, Kochi, Kolkata, Ahmedabad + one more), refreshed March 2026.
AECORD_MATERIAL_PRICES = {
    "source": "AECORD Construction Cost Index 2026 (aecord.com/tools/construction-cost-index)",
    "refreshed": "2026-03",
    "cities_covered": 10,
    "materials": {
        "cement_opc_53_grade": {"unit": "50kg bag", "avg_inr": 384, "range_inr": [342, 433]},
        "cement_ppc": {"unit": "50kg bag", "avg_inr": 364, "range_inr": None},
        "tmt_fe500d_12mm": {"unit": "kg", "avg_inr": 57, "range_inr": [50, 64]},
        "ready_mix_concrete_m20": {"unit": "cubic metre", "avg_inr": 5561, "range_inr": None},
        "river_sand": {"unit": "cubic metre", "avg_inr": 2831, "range_inr": None},
    },
}


def _resolve_etenders_csv_url() -> str:
    req = urllib.request.Request(ETENDERS_PACKAGE_API, headers={"User-Agent": BROWSER_UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    resources = payload["result"]["resources"]
    csv_resources = [r for r in resources if r.get("format", "").lower().lstrip(".") == "csv"]
    if not csv_resources:
        raise RuntimeError("No CSV resource found on data.gov.ie eTenders dataset page")
    return csv_resources[0]["url"]


def fetch_etenders(output_dir: Path, force: bool = False) -> None:
    target = output_dir / "etenders_construction.csv"
    if target.exists() and not force:
        print(f"[etenders] cache present at {target}, skipping live fetch (use --force to refresh)")
        return

    try:
        csv_url = _resolve_etenders_csv_url()
        print(f"[etenders] downloading {csv_url}")
        req = urllib.request.Request(csv_url, headers={"User-Agent": BROWSER_UA})
        with urllib.request.urlopen(req, timeout=120) as resp:
            raw_bytes = resp.read()
    except (urllib.error.URLError, TimeoutError, RuntimeError) as e:
        if target.exists():
            print(f"[etenders] live fetch failed ({e}); keeping existing cached snapshot")
            return
        print(f"[etenders] live fetch failed ({e}) and no cached snapshot exists — cannot proceed", file=sys.stderr)
        raise

    text = raw_bytes.decode("cp1252")
    reader = csv.DictReader(text.splitlines())
    rows = []
    for row in reader:
        if row.get("Contract Type") != "Works":
            continue
        if not row.get("Sum of Awarded Value (€)", "").strip():
            continue
        rows.append({col: row.get(col, "") for col in ETENDERS_COLUMNS})

    output_dir.mkdir(parents=True, exist_ok=True)
    with open(target, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=ETENDERS_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"[etenders] wrote {len(rows)} Works-category awarded contracts to {target}")


def write_cpwd_price_index(output_dir: Path, force: bool = False) -> None:
    target = output_dir / "cpwd_price_index.csv"
    if target.exists() and not force:
        print(f"[cpwd] cache present at {target}, skipping (use --force to rewrite)")
        return
    output_dir.mkdir(parents=True, exist_ok=True)
    fieldnames = ["date", "material", "price_inr_per_tonne", "price_inr_per_litre", "aipi"]
    with open(target, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in CPWD_PRICE_INDEX_ANCHORS:
            writer.writerow({k: row.get(k, "") for k in fieldnames})
    print(f"[cpwd] wrote {len(CPWD_PRICE_INDEX_ANCHORS)} verified anchor points to {target}")


def write_aecord_snapshot(output_dir: Path, force: bool = False) -> None:
    target = output_dir / "aecord_material_prices.json"
    if target.exists() and not force:
        print(f"[aecord] cache present at {target}, skipping (use --force to rewrite)")
        return
    output_dir.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        json.dump(AECORD_MATERIAL_PRICES, f, indent=2)
    print(f"[aecord] wrote material price snapshot to {target}")


def fetch_kaggle_datasets(output_dir: Path, force: bool = False) -> None:
    """Optional: only runs if `kaggle` CLI + ~/.kaggle/kaggle.json are configured.
    Not on the demo-critical path — these ground delivery-delay distribution
    *shape* only, and are non-construction datasets used for that purpose alone.
    """
    import shutil
    import subprocess

    if shutil.which("kaggle") is None:
        print("[kaggle] `kaggle` CLI not installed — skipping (pip install kaggle if needed)")
        return

    kaggle_dir = output_dir / "kaggle"
    datasets = {
        "procurement_kpi": "shahriarkabir/procurement-kpi-analysis-dataset",
        "scms_shipment_pricing": "sawandikirby/supply-chain-shipment-pricing-data",
    }
    for name, slug in datasets.items():
        dest = kaggle_dir / name
        if dest.exists() and not force:
            print(f"[kaggle] cache present at {dest}, skipping")
            continue
        dest.mkdir(parents=True, exist_ok=True)
        print(f"[kaggle] downloading {slug}")
        try:
            subprocess.run(
                ["kaggle", "datasets", "download", "-d", slug, "-p", str(dest), "--unzip"],
                check=True,
                timeout=120,
            )
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
            print(f"[kaggle] failed to fetch {slug}: {e} — skipping (not demo-critical)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--force", action="store_true", help="Re-fetch/rewrite even if cache exists")
    parser.add_argument("--skip-kaggle", action="store_true", help="Don't attempt optional Kaggle downloads")
    args = parser.parse_args()

    fetch_etenders(args.output_dir, force=args.force)
    write_cpwd_price_index(args.output_dir, force=args.force)
    write_aecord_snapshot(args.output_dir, force=args.force)
    if not args.skip_kaggle:
        fetch_kaggle_datasets(args.output_dir, force=args.force)

    print("\nDone. real_anchors/ is safe to commit — generate_pos.py etc. should read from it,")
    print("never re-fetch live, so demo day has zero internet dependency.")


if __name__ == "__main__":
    main()
