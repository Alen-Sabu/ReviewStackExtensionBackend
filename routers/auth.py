from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from auth.deps import get_current_user
from db.models import User
from db.session import get_db
from schemas.auth import GithubAuthRequest, RefreshRequest, TokenResponse, UserOut
from services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/github", response_model=TokenResponse)
async def auth_github(body: GithubAuthRequest, db: Session = Depends(get_db)):
    return await auth_service.login_with_github(db, body.access_token)


@router.post("/refresh")
def auth_refresh(body: RefreshRequest):
    return auth_service.refresh_access_token(body.refresh_token)


@router.get("/user", response_model=UserOut)
def auth_get_user(user: User = Depends(get_current_user)):
    return UserOut.model_validate(user)
