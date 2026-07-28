from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter()

def not_implemented():
    return JSONResponse(status_code=501, content={"status": "not_implemented", "message": "Coming soon"})

@router.post("/run")
async def run_negotiation_sim():
    """Stub: Run negotiation simulation"""
    return not_implemented()
