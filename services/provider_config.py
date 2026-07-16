from sqlalchemy.orm import Session

from db.models import ProviderConfig
from schemas.provider import ProviderSettingsRequest
from security.crypto import decrypt_secret, encrypt_secret


def upsert(db: Session, user_id: int, body: ProviderSettingsRequest) -> dict:
    row = (
        db.query(ProviderConfig)
        .filter(ProviderConfig.user_id == user_id)
        .one_or_none()
    )

    if row is None:
        row = ProviderConfig(user_id=user_id)
        db.add(row)

    row.provider = body.provider.lower()
    if body.model is not None:
        row.model = body.model
    if body.base_url is not None:
        row.base_url = body.base_url
    if body.api_key:
        row.api_key_encrypted = encrypt_secret(body.api_key)

    db.commit()
    db.refresh(row)

    return {
        "status": "ok",
        "provider": row.provider,
        "model": row.model,
        "base_url": row.base_url,
    }


def get_for_user(db: Session, user_id: int) -> dict | None:
    row = (
        db.query(ProviderConfig)
        .filter(ProviderConfig.user_id == user_id)
        .one_or_none()
    )
    if row is None:
        return None

    api_key = None
    if row.api_key_encrypted:
        api_key = decrypt_secret(row.api_key_encrypted)

    return {
        "provider": row.provider,
        "model": row.model,
        "base_url": row.base_url,
        "api_key": api_key,
    }
