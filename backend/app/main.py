import json
import logging

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    audit_router,
    auth_router,
    collusion_router,
    contracts_router,
    dashboard_router,
    ghostpo_router,
    health_router,
    invoices_router,
    negotiation_router,
    vendors_router,
    voice_router,
)
from app.api.auth_deps import get_current_user
from app.config import settings


class JsonFormatter(logging.Formatter):
    def format(self, record):
        log_record = {
            "level": record.levelname,
            "message": record.getMessage(),
            "time": self.formatTime(record, self.datefmt),
            "name": record.name,
        }
        if record.exc_info:
            log_record["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(log_record)

logger = logging.getLogger()
logger.setLevel(logging.INFO)
handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
for h in logger.handlers[:]:
    logger.removeHandler(h)
logger.addHandler(handler)

app = FastAPI(
    title="Meridian API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        *([] if not settings.FRONTEND_URL else [settings.FRONTEND_URL]),
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    logger.info("Meridian API starting...")
    # Warm the STT model here, not on the first request — cold-loading it
    # takes ~6s and, without this, the first request(s) after any restart
    # can silently return empty transcripts. See backend/app/voice/stt.py
    # module docstring ("COLD-START PITFALL") for the full story.
    import asyncio

    from app.voice.stt import preload_model
    asyncio.create_task(preload_model())
    logger.info("STT model preloading in background.")

    from app.workers.contract_pipeline import reconcile_orphaned_contracts
    await reconcile_orphaned_contracts()

    # Pre-warm dashboard briefing cache in the background so the first
    # user to open the dashboard gets an instant response instead of
    # waiting 2-3 minutes for LLM+TTS generation.
    from app.api.dashboard import _background_refresh
    asyncio.create_task(_background_refresh())
    logger.info("Dashboard briefing pre-warm started in background.")

signed_in = [Depends(get_current_user)]

app.include_router(health_router, prefix="/api/v1")
app.include_router(contracts_router, prefix="/api/v1/contracts", tags=["Contracts"], dependencies=signed_in)
app.include_router(ghostpo_router, prefix="/api/v1/ghostpo", tags=["GhostPO"], dependencies=signed_in)
app.include_router(invoices_router, prefix="/api/v1/invoices", tags=["Invoices"], dependencies=signed_in)
app.include_router(vendors_router, prefix="/api/v1/vendors", tags=["Vendors"], dependencies=signed_in)
app.include_router(voice_router, prefix="/api/v1/voice", tags=["Voice"], dependencies=signed_in)
app.include_router(negotiation_router, prefix="/api/v1/negotiation-sim", tags=["Negotiation"], dependencies=signed_in)
app.include_router(collusion_router, prefix="/api/v1/collusion", tags=["Collusion"], dependencies=signed_in)
app.include_router(audit_router, prefix="/api/v1/audit", tags=["Audit"], dependencies=signed_in)
app.include_router(dashboard_router, prefix="/api/v1/dashboard", tags=["Dashboard"], dependencies=signed_in)
app.include_router(auth_router, prefix="/api/v1", tags=["Auth"])
