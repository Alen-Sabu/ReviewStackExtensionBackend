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
    value: str  
    preview: str = ""
    file_path: str = ""


