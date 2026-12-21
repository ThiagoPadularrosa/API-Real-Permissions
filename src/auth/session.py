import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Response, Request, HTTPException, status
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.core.config import get_settings
from src.models.user_session import UserSession

settings = get_settings()
COOKIE_NAME = settings.session_cookie_name
SESSION_MAX_AGE = settings.session_max_age


def _hash_token(raw_token: str) -> str:
    return hmac.new(
        settings.session_secret_key.get_secret_value().encode("utf-8"),
        raw_token.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


async def create_session(db: AsyncSession, response: Response, user_id: int) -> None:
    raw_token = secrets.token_urlsafe(32)
    token_hash = _hash_token(raw_token)
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=SESSION_MAX_AGE)

    db_session = UserSession(
        token_hash=token_hash,
        user_id=user_id,
        expires_at=expires_at,
    )
    db.add(db_session)
    await db.commit()

    response.set_cookie(
        key=COOKIE_NAME,
        value=raw_token,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite=settings.session_cookie_samesite,
        max_age=SESSION_MAX_AGE,
    )



async def get_current_user(request, db):
    raw_token = request.cookies.get(COOKIE_NAME)
    if not raw_token:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            detail="NO active session found. Please log in.",
        )

    token_hash = _hash_token(raw_token)
    now = datetime.now(timezone.utc)

    stmt = (
        select(UserSession)
        .options(selectinload(UserSession.user))
        .where(
            UserSession.token_hash == token_hash,
            UserSession.expires_at > now,
        )
    )
    result = await db.execute(stmt)
    user_session = result.scalar_one_or_none()

    if not user_session:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Session expired or invalid")

    return user_session.user


async def destroy_session(request: Request, response: Response, db: AsyncSession) -> None:
    raw_token = request.cookies.get(COOKIE_NAME)
    if raw_token:
        token_hash = _hash_token(raw_token)
        await db.execute(delete(UserSession).where(UserSession.token_hash == token_hash))
        await db.commit()

    response.delete_cookie(key=COOKIE_NAME)