from sqlalchemy.orm import Session

from auth.github import fetch_github_user
from auth.jwt import create_access_token, create_refresh_token, decode_token
from db.models import User
from schemas.auth import TokenResponse, UserOut


async def login_with_github(db: Session, access_token: str) -> TokenResponse:
    gh = await fetch_github_user(access_token)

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


def refresh_access_token(refresh_token: str) -> dict:
    payload = decode_token(refresh_token, expected_type="refresh")
    user_id = int(payload["sub"])
    return {
        "access_token": create_access_token(user_id),
        "token_type": "bearer",
    }
