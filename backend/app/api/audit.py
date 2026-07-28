from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter()

def not_implemented():
    return JSONResponse(status_code=501, content={"status": "not_implemented", "message": "Coming soon"})

@router.get("/{entity_type}/{entity_id}")
async def get_audit_logs(entity_type: str, entity_id: str):
    """Stub: Get audit logs for entity"""
    return not_implemented()
