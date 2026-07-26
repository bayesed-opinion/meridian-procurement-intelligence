"""Demo project/org IDs shared across the app.

Mirrors the NAMESPACE + naming scheme in data/synthetic/common.py exactly
(copied, not imported -- that module lives outside the backend package) so
that once T-116's seed script creates real `projects` rows, this resolves
to the same deterministic UUID rather than a second, orphaned project.
"""
import uuid

NAMESPACE = uuid.UUID("6f6d6572-6964-6961-6e00-000000000001")
DEMO_PROJECT_ID = uuid.uuid5(NAMESPACE, "meridian-demo-project")
DEMO_ORG_ID = uuid.uuid5(NAMESPACE, "meridian-demo-org")
