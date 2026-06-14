from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any 

@dataclass 
class ChatMessage:
    role: str 
    content: str 

@dataclass  
class ChatOptions: 
    temperature: float = 0.2 
    max_tokens: int = 2048 
    extra: dict[str, Any] = field(default_factory=dict) 

@dataclass  
class LLMTimings: 
    total_ms: int | None = None  
    load_ms: int | None = None   
    prompt_eval_ms: int | None = None   
    eval_ms: int | None = None   
    prompt_tokens: int | None = None   
    output_tokens: int | None = None   

@dataclass 
class ChatResponse: 
    content: str 
    timing: LLMTimings = field(default_factory=LLMTimings) 
    raw: dict[str, Any] = field(default_factory=dict)  

@dataclass  
class StreamChunk: 
    delta: str 
    done: bool = False 
    timing: LLMTimings | None = None  
    raw: dict[str, Any] = field(default_factory=dict)   

class LLMProvider(ABC): 
    @abstractmethod
    async def chat(
        self,
        messages: list[ChatMessage],
        options: ChatOptions | None = None,
    ) -> ChatResponse:
        """Full response in one call."""
    
    @abstractmethod
    async def stream(
        self,
        messages: list[ChatMessage],
        options: ChatOptions | None = None,
    ) -> AsyncIterator[StreamChunk]:
        """Yield incremental text chunks."""
        yield StreamChunk(delta="") 
