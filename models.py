from pydantic import BaseModel

class IndexRequest(BaseModel):
    repo_path: str

class ReviewRequest(BaseModel): 
    repo_path: str 
    file_path: str
    function_code: str
    language: str 
    conversation: list[dict] = []
    user_reply: str | None = None

class FeedbackRequest(BaseModel):
    repo_path: str
    message_id: str
    value: str  # "up" | "down"
    preview: str = ""
    file_path: str = ""


class ProviderSettingsRequest(BaseModel):
    provider: str                    
    model: str | None = None
    api_key: str | None = None       
    base_url: str | None = None

class ProviderTestRequest(BaseModel):
    provider: str | None = None      
    model: str | None = None
    api_key: str | None = None
    base_url: str | None = None