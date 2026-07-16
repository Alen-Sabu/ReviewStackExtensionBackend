from pydantic import BaseModel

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