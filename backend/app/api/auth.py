from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta, timezone
from jose import jwt
from google.oauth2 import id_token
from google.auth.transport import requests

from app.database import get_db
from app.config import get_settings, Settings
from app.models.user import User
from app.api.auth_deps import get_current_user

router = APIRouter(prefix="/auth")

class GoogleAuthRequest(BaseModel):
    id_token: str

@router.post("/google")
async def auth_google(req: GoogleAuthRequest, db: AsyncSession = Depends(get_db), settings: Settings = Depends(get_settings)):
    try:
        # Verify the token
        idinfo = id_token.verify_oauth2_token(
            req.id_token, requests.Request(), settings.GOOGLE_CLIENT_ID
        )
    except ValueError:
        # Invalid token
        raise HTTPException(status_code=401, detail="Invalid Google token")

    email = idinfo.get("email")
    name = idinfo.get("name", "Unknown User")
    
    if not email:
        raise HTTPException(status_code=400, detail="No email provided by Google")

    # Find or create user
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalars().first()

    if not user:
        user = User(email=email, name=name, role="user")
        db.add(user)
        await db.commit()
        await db.refresh(user)

    # Issue JWT token
    access_token_expires = timedelta(hours=24)
    expire = datetime.now(timezone.utc) + access_token_expires
    to_encode = {"sub": str(user.id), "email": user.email, "exp": expire}
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")

    return {
        "access_token": encoded_jwt,
        "token_type": "bearer",
        "user": {
            "id": str(user.id),
            "email": user.email,
            "name": user.name,
            "role": user.role
        }
    }

import uuid

@router.get("/me")
async def get_me(current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.id == uuid.UUID(current_user["sub"])))
    user = result.scalars().first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "id": str(user.id),
        "email": user.email,
        "name": user.name,
        "role": user.role
    }
