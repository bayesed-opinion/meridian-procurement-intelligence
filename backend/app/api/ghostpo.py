from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter()

def not_implemented():
    return JSONResponse(status_code=501, content={"status": "not_implemented", "message": "Coming soon"})

@router.post("/analyze")
async def analyze_ghostpo():
    """Stub: Analyze for GhostPOs"""
    return not_implemented()

@router.get("/watchlist")
async def get_watchlist():
    """Stub: Get GhostPO watchlist"""
    return not_implemented()
