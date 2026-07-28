"""Shared constants/helpers for the data/synthetic generators (T-107, T-119, ...).

All entity IDs are deterministic UUID5s derived from a fixed namespace, so
re-running any generator (or running them in any order) always produces the
same IDs — required for `seed_database.py`'s UPSERT idempotency and for
cross-referencing FKs (e.g. a PO's `vendor_id`) across separately-run scripts.
"""

import csv
import statistics
import uuid
from pathlib import Path

NAMESPACE = uuid.UUID("6f6d6572-6964-6961-6e00-000000000001")

REAL_ANCHORS_DIR = Path(__file__).parent / "real_anchors"
GENERATED_DIR = Path(__file__).parent.parent / "generated"

DEMO_PROJECT_ID = str(uuid.uuid5(NAMESPACE, "meridian-demo-project"))


def stable_id(*parts: str) -> str:
    """Deterministic UUID5 for a given entity, e.g. stable_id('vendor', 'BuildCorp')."""
    return str(uuid.uuid5(NAMESPACE, "|".join(parts)))


def load_etenders_value_multipliers() -> list[float]:
    """Real Ireland eTenders 'Works'-category awarded-value distribution, normalized
    to multipliers of the dataset median. Used to shape (not set) synthetic PO
    values — apply `value = vendor_avg_order_value * multiplier` so the *spread and
    skew* is grounded in a real construction-procurement dataset while the
    *magnitude* stays anchored to each vendor's demo-scripted average.
    See CLAUDE.md / [[project-real-data-anchors]] for why absolute eTenders values
    (enterprise-scale, up to billions of EUR) aren't usable directly.
    """
    path = REAL_ANCHORS_DIR / "etenders_construction.csv"
    values: list[float] = []
    with open(path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            raw = row.get("Sum of Awarded Value (€)", "").strip()
            if not raw:
                continue
            try:
                v = float(raw)
            except ValueError:
                continue
            if v > 0:
                values.append(v)
    median = statistics.median(values)
    return [v / median for v in values]
