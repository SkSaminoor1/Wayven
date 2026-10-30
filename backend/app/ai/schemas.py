from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class AIProviderType(str, Enum):
    MOCK = "mock"
    OPENAI = "openai"
    GEMINI = "gemini"


class AIMessageRole(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


class AIMessage(BaseModel):
    role: AIMessageRole
    content: str


class AICompletionRequest(BaseModel):
    prompt: Optional[str] = None
    messages: Optional[List[AIMessage]] = None
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: Optional[int] = Field(default=None, ge=1, le=8192)
    stop: Optional[List[str]] = None
    system_instruction: Optional[str] = None


class AICompletionResponse(BaseModel):
    text: str
    provider: str
    model: str
    finish_reason: Optional[str] = "stop"
    usage: Optional[Dict[str, int]] = Field(default_factory=dict)
    is_simulated: bool = False


class AIProviderHealth(BaseModel):
    provider: str
    is_enabled: bool
    is_healthy: bool
    model: str
    is_simulated: bool
    error: Optional[str] = None

