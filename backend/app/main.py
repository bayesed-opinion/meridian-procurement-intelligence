from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging
import json
from app.api import (
    health_router,
    contracts_router,
    ghostpo_router,
    invoices_router,
    vendors_router,
    voice_router,
    negotiation_router,
    collusion_router,
    audit_router,
    dashboard_router,
    auth_router,
)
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
    #
    # This MUST be awaited, not fired as a background task: Cloud Run marks
    # an instance ready for traffic as soon as this startup handler returns,
    # so a create_task() here let real requests land on a cold model and
    # race the load -- exactly the "cascades into empty transcripts right
    # after a restart" scenario the docstring warns about, except triggered
    # by every scale-from-zero cold start instead of a rare manual restart.
    # See docs/15_change_log.md, 2026-08-20 entry.
    from app.voice.stt import preload_model
    import asyncio
    await preload_model()
    logger.info("STT model preloaded.")

    from app.workers.contract_pipeline import reconcile_orphaned_contracts
    await reconcile_orphaned_contracts()

    # Pre-warm dashboard briefing cache in the background so the first
    # user to open the dashboard gets an instant response instead of
    # waiting 2-3 minutes for LLM+TTS generation.
    from app.api.dashboard import _background_refresh
    asyncio.create_task(_background_refresh())
    logger.info("Dashboard briefing pre-warm started in background.")

app.include_router(health_router, prefix="/api/v1")
app.include_router(contracts_router, prefix="/api/v1/contracts", tags=["Contracts"])
app.include_router(ghostpo_router, prefix="/api/v1/ghostpo", tags=["GhostPO"])
app.include_router(invoices_router, prefix="/api/v1/invoices", tags=["Invoices"])
app.include_router(vendors_router, prefix="/api/v1/vendors", tags=["Vendors"])
app.include_router(voice_router, prefix="/api/v1/voice", tags=["Voice"])
app.include_router(negotiation_router, prefix="/api/v1/negotiation-sim", tags=["Negotiation"])
app.include_router(collusion_router, prefix="/api/v1/collusion", tags=["Collusion"])
app.include_router(audit_router, prefix="/api/v1/audit", tags=["Audit"])
app.include_router(dashboard_router, prefix="/api/v1/dashboard", tags=["Dashboard"])
app.include_router(auth_router, prefix="/api/v1", tags=["Auth"])


