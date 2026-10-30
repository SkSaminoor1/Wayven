from typing import Optional
from app.core.config import settings
from app.ai.base import IAIProvider
from app.ai.schemas import AIProviderType
from app.ai.mock_provider import MockAIProvider
from app.ai.openai_provider import OpenAIProvider
from app.ai.gemini_provider import GeminiProvider
from app.ai.exceptions import AIConfigurationError


class AIProviderFactory:
    """
    Factory to resolve, instantiate, and validate the active AI Provider.
    Respects AI_ENABLED, AI_PROVIDER, and credential configuration.
    Configures one active provider at a time; defaults to MockAIProvider.
    """

    @classmethod
    def get_provider(
        cls,
        provider_type: Optional[str] = None,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
    ) -> IAIProvider:
        # Determine provider type from argument or global settings
        p_type = (provider_type or settings.AI_PROVIDER or "mock").strip().lower()
        timeout = timeout_seconds or settings.AI_TIMEOUT_SECONDS
        max_tokens = settings.AI_MAX_OUTPUT_TOKENS

        if p_type in (AIProviderType.MOCK.value, "mock"):
            return MockAIProvider(model=model or settings.AI_MODEL)

        if p_type in (AIProviderType.OPENAI.value, "openai"):
            key = api_key or settings.OPENAI_API_KEY
            if not key or not key.strip():
                raise AIConfigurationError(
                    "Cannot initialize OpenAI provider: OPENAI_API_KEY is not configured.",
                    provider="openai",
                )
            return OpenAIProvider(
                api_key=key,
                model=model or settings.AI_MODEL,
                timeout_seconds=timeout,
                max_output_tokens=max_tokens,
            )

        if p_type in (AIProviderType.GEMINI.value, "gemini"):
            key = api_key or settings.GEMINI_API_KEY
            if not key or not key.strip():
                raise AIConfigurationError(
                    "Cannot initialize Gemini provider: GEMINI_API_KEY is not configured.",
                    provider="gemini",
                )
            return GeminiProvider(
                api_key=key,
                model=model or settings.AI_MODEL,
                timeout_seconds=timeout,
                max_output_tokens=max_tokens,
            )

        raise AIConfigurationError(
            f"Unsupported AI provider '{p_type}'. Supported providers: mock, openai, gemini.",
            provider=p_type,
        )


def get_ai_provider() -> IAIProvider:
    """FastAPI dependency for accessing the active AI provider."""
    return AIProviderFactory.get_provider()

