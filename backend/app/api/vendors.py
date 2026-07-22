from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter()

def not_implemented():
    return JSONResponse(status_code=501, content={"status": "not_implemented", "message": "Coming soon"})

@router.post("/compare")
async def compare_vendors():
    """Stub: Compare vendors"""
    return not_implemented()

@router.post("/counterfactual/recompute")
async def recompute_counterfactual():
    """Stub: Recompute vendor counterfactual"""
    return not_implemented()
