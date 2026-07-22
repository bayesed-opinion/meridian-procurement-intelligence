from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter()

def not_implemented():
    return JSONResponse(status_code=501, content={"status": "not_implemented", "message": "Coming soon"})

@router.post("/query")
async def query_voice():
    """Stub: Voice query endpoint"""
    return not_implemented()
