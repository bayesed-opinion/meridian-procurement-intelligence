from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter()

def not_implemented():
    return JSONResponse(status_code=501, content={"status": "not_implemented", "message": "Coming soon"})

@router.post("/upload")
async def upload_contract():
    """Stub: Upload a new contract"""
    return not_implemented()

@router.get("/{contract_id}")
async def get_contract(contract_id: str):
    """Stub: Get contract by ID"""
    return not_implemented()

@router.get("/{contract_id}/status")
async def get_contract_status(contract_id: str):
    """Stub: Get contract processing status"""
    return not_implemented()

@router.post("/{contract_id}/analyze")
async def analyze_contract(contract_id: str):
    """Stub: Analyze a contract"""
    return not_implemented()
