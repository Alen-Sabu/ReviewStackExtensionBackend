import httpx 
from fastapi import HTTPException, status 

GITHUB_USER_URL = "https://api.github.com/user"
GITHUB_EMAILS_URL = "https://api.github.com/user/emails"

async def fetch_github_user(access_token: str) -> dict:
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/vnd.github+json", 
        "X-GitHub-Api-Version": "2022-11-28",
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(GITHUB_USER_URL, headers=headers)
        if resp.status_code == 401:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid GitHub access token", 
            )
        if resp.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY, 
                detail=f"GitHub API error: {resp.status_code} {resp.text}",
            )
            
        data = resp.json()

        email = data.get("email")
        if not email:
            email_resp = await client.get(GITHUB_EMAILS_URL, headers=headers)
            if email_resp.status_code == 200:
                emails = email_resp.json()
                primary = next(
                    (e for e in emails if e.get("primary") and e.get("verified")),
                    None, 
                )
                email = primary.get("email") if primary else None

    github_id = data.get("id")
    login = data.get("login")
    if github_id is None or not login:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="GitHub user response missing id/login",
        )
    
    return {
        "github_id": str(github_id),
        "login": login, 
        "email": email, 
        "avatar_url": data.get("avatar_url"),
    }