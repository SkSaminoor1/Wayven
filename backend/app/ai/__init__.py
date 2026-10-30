"""
Wayven AI Architecture Package.
Exposes abstract AI provider interfaces, concrete adapters (Mock, OpenAI, Gemini),
factory resolution, token budget safety, and health validation.
"""

from app.ai.base import IAIProvider
from app.ai.schemas import (
    AIProviderType,
    AIMessageRole,
    AIMessage,
    AICompletionRequest,
    AICompletionResponse,
    AIProviderHealth,
)
from app.ai.exceptions import (
    AIError,
    AIConfigurationError,
    AIAuthenticationError,
    AITimeoutError,
    AIProviderServiceError,
)
from app.ai.mock_provider import MockAIProvider
from app.ai.openai_provider import OpenAIProvider
from app.ai.gemini_provider import GeminiProvider
from app.ai.factory import AIProviderFactory, get_ai_provider

__all__ = [
    "IAIProvider",
    "AIProviderType",
    "AIMessageRole",
    "AIMessage",
    "AICompletionRequest",
    "AICompletionResponse",
    "AIProviderHealth",
    "AIError",
    "AIConfigurationError",
    "AIAuthenticationError",
    "AITimeoutError",
    "AIProviderServiceError",
    "MockAIProvider",
    "OpenAIProvider",
    "GeminiProvider",
    "AIProviderFactory",
    "get_ai_provider",
]

