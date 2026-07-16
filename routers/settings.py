from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from auth.deps import get_current_user
from db.models import User
from db.session import get_db
from schemas.provider import ProviderSettingsRequest, ProviderTestRequest
from services import provider_config as provider_config_service
from settings.test import test_provider as run_provider_test

router = APIRouter(prefix="/settings", tags=["settings"])


@router.post("/provider")
def set_provider(
    req: ProviderSettingsRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not req.provider:
        raise HTTPException(status_code=400, detail="Provider is required")
    return provider_config_service.upsert(db, user.id, req)


@router.post("/test")
async def test_provider_endpoint(
    req: ProviderTestRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return await run_provider_test(req, user_id=user.id, db=db)
