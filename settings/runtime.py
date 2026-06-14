from typing import TypedDict 

class ProviderSettings(TypedDict, total=False):
    provider: str 
    model: str 
    api_key: str  
    base_url: str  

provider_settings: ProviderSettings = {} 

def set_provider_settings(
    *, 
    provider: str,  
    model: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
) -> ProviderSettings:
    provider_settings["provider"] = provider.lower()
    if model:
        provider_settings["model"] = model
    if api_key:
        provider_settings["api_key"] = api_key
    if base_url:
        provider_settings["base_url"] = base_url
    return provider_settings.copy()

def get_provider_settings() -> ProviderSettings:
    return provider_settings.copy()

def clear_provider_settings():
    provider_settings.clear()

    