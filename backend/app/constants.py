"""Demo project/org/user IDs shared across the app.

Mirrors the NAMESPACE + naming scheme in data/synthetic/common.py exactly
(copied, not imported -- that module lives outside the backend package) so
that once T-116's seed script creates real `projects` rows, this resolves
to the same deterministic UUID rather than a second, orphaned project.

Note: seed_database.py separately hardcodes its own literal USER_ID
("00000000-...-010"), not derived from this NAMESPACE -- a pre-existing
inconsistency between that script's manual IDs and this uuid5 scheme, not
introduced here. DEMO_USER_ID follows this file's own established
convention (matching DEMO_PROJECT_ID/DEMO_ORG_ID) so voice.py's
get-or-create works the same way contracts.py's does, independent of
whether the seed script has run.
"""
import uuid

NAMESPACE = uuid.UUID("6f6d6572-6964-6961-6e00-000000000001")
DEMO_PROJECT_ID = uuid.uuid5(NAMESPACE, "meridian-demo-project")
DEMO_ORG_ID = uuid.uuid5(NAMESPACE, "meridian-demo-org")
DEMO_USER_ID = uuid.uuid5(NAMESPACE, "meridian-demo-user")
