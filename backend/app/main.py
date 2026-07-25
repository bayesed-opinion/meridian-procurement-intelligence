from fastapi import FastAPI

from app.api import collusion

app = FastAPI(title='Meridian')

# Only the collusion router is registered so far (T-305) -- other engines'
# routers (contracts, ghostpo, vendors, voice, etc.) are still empty stubs
# and get included here as each one lands.
app.include_router(collusion.router)
