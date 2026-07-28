"""T-305: POST /collusion/analyze.

Scope note: writes to `collusion_signals` are not implemented here. The
`CollusionSignal` model landed upstream (merged 2026-07-28) so persisting is
no longer blocked on the model existing -- wiring the DB write is follow-up
work, just no longer for the reason this comment used to say.
"""

from fastapi import APIRouter

from app.engines.collusion_engine import analyze_collusion
from app.schemas.collusion import CollusionAnalyzeRequest, CollusionAnalyzeResponse

router = APIRouter()


@router.post("/analyze", response_model=CollusionAnalyzeResponse)
def analyze(request: CollusionAnalyzeRequest) -> CollusionAnalyzeResponse:
    result = analyze_collusion()
    return CollusionAnalyzeResponse(**result)
