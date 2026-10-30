from abc import ABC, abstractmethod
from app.ai.schemas import (
    AICompletionRequest,
    AICompletionResponse,
    AIProviderHealth,
)


class IAIProvider(ABC):
    """
    Abstract AI Provider Interface for Wayven.
    Enforces unified completions, token budgeting, timeout handling, and health probing.
    """

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the unique provider name."""
        pass

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Return the model identifier configured for this provider."""
        pass

    @abstractmethod
    async def generate_completion(
        self, request: AICompletionRequest
    ) -> AICompletionResponse:
        """
        Generate completion text from prompt or message list.
        Must respect timeout and token budget policies.
        """
        pass

    @abstractmethod
    async def check_health(self) -> AIProviderHealth:
        """
        Probe provider configuration and credential readiness.
        Returns AIProviderHealth without incurring live billing costs.
        """
        pass

