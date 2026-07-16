from datetime import datetime, timedelta, timezone

import jwt
from fastapi import HTTPException, status

from core.config import JWT_ACCESS_TTL_MIN, JWT_REFRESH_TTL_DAYS, JWT_SECRET

JWT_ALG = "HS256"


def _require_secret() -> str:
    if not JWT_SECRET:
        raise RuntimeError("JWT_SECRET is not set")
    return JWT_SECRET


def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=JWT_ACCESS_TTL_MIN),
    }
    return jwt.encode(payload, _require_secret(), algorithm=JWT_ALG)


def create_refresh_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "type": "refresh",
        "iat": now,
        "exp": now + timedelta(days=JWT_REFRESH_TTL_DAYS),
    }
    return jwt.encode(payload, _require_secret(), algorithm=JWT_ALG)


def decode_token(token: str, expected_type: str) -> dict:
    try:
        payload = jwt.decode(token, _require_secret(), algorithms=[JWT_ALG])
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        ) from exc

    if payload.get("type") != expected_type:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Expected {expected_type} token",
        )

    if "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )

    return payload
