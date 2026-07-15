
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from auth.github import fetch_github_user
from db.models import User
from db.session import get_db
from auth.jwt import create_access_token, create_refresh_token, decode_token
from auth.deps import get_current_user


router = APIRouter(prefix="/auth", tags=["auth"])

class GithubAuthRequest(BaseModel): 
    access_token: str

class RefreshRequest(BaseModel): 
    refresh_token: str

class UserOut(BaseModel): 
    id: int 
    github_id: str 
    login: str 
    email: str | None 
    avatar_url: str | None  

    model_config = {"from_attributes": True}

class TokenResponse(BaseModel): 
    access_token: str 
    refresh_token: str 
    token_type: str = "bearer"
    user: UserOut 

@router.post("/github", response_model=TokenResponse)
async def auth_github(body: GithubAuthRequest, db: Session = Depends(get_db)): 
    gh = await fetch_github_user(body.access_token)

    user = db.query(User).filter(User.github_id == gh["github_id"]).one_or_none()
    if user is None: 
        user = User(
            github_id=gh["github_id"],
            login=gh["login"],
            email=gh["email"],
            avatar_url=gh["avatar_url"],
        )
        db.add(user)
    else:
        user.login = gh["login"]
        user.email = gh["email"]
        user.avatar_url = gh["avatar_url"]

    db.commit()
    db.refresh(user)

    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
        user=UserOut.model_validate(user),
    )

@router.post("/refresh")
def auth_refresh(body: RefreshRequest): 
    payload = decode_token(body.refresh_token, expected_type="refresh")
    user_id = int(payload["sub"])
    return {
        "access_token": create_access_token(user_id), 
        "token_type": "bearer",
    }

@router.get("/user", response_model=UserOut)
def auth_get_user(user: User = Depends(get_current_user)): 
    return UserOut.model_validate(user)