import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import collusion, health
from app.config import settings
from app.logging_config import configure_logging

configure_logging()
logger = logging.getLogger(__name__)

app = FastAPI(title='Meridian')
logger.info("Meridian backend starting up, app_env=%s", settings.APP_ENV)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Only collusion (T-305) and health (T-102) are registered so far -- other
# engines' routers (contracts, ghostpo, vendors, voice, etc.) are still empty
# stubs and get included here as each one lands.
app.include_router(collusion.router)
app.include_router(health.router)
