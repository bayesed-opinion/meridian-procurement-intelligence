from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter()

def not_implemented():
    return JSONResponse(status_code=501, content={"status": "not_implemented", "message": "Coming soon"})

@router.get("/")
async def get_dashboard():
    """Stub: Get dashboard data"""
    return not_implemented()
