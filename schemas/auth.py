from pydantic import BaseModel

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