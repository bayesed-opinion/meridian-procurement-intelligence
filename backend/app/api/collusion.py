from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter()

def not_implemented():
    return JSONResponse(status_code=501, content={"status": "not_implemented", "message": "Coming soon"})

@router.post("/analyze")
async def analyze_collusion():
    """Stub: Analyze for collusion"""
    return not_implemented()
