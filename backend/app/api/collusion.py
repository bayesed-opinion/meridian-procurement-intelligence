"""T-305: POST /collusion/analyze.

Scope note: writes to `collusion_signals` are not implemented here -- that
table has no SQLAlchemy model yet (backend/app/models/collusion.py is an
empty stub, and only Hiruthik may add models per CLAUDE.md). This endpoint
computes and returns the result live each call rather than persisting it;
wiring the DB write is follow-up work once the model exists.
"""

from fastapi import APIRouter

from app.engines.collusion_engine import analyze_collusion
from app.schemas.collusion import CollusionAnalyzeRequest, CollusionAnalyzeResponse

router = APIRouter(prefix="/collusion", tags=["collusion"])


@router.post("/analyze", response_model=CollusionAnalyzeResponse)
def analyze(request: CollusionAnalyzeRequest) -> CollusionAnalyzeResponse:
    result = analyze_collusion()
    return CollusionAnalyzeResponse(**result)
