import asyncio
from typing import Optional
from app.ai.base import IAIProvider
from app.ai.schemas import (
    AICompletionRequest,
    AICompletionResponse,
    AIProviderHealth,
)


class MockAIProvider(IAIProvider):
    """
    Zero-spend simulated AI provider for development, testing, and offline operations.
    Produces deterministic, structured responses without external API calls or latency spikes.
    """

    def __init__(
        self,
        model: Optional[str] = None,
        custom_response: Optional[str] = None,
        should_fail: bool = False,
        simulated_delay: float = 0.0,
    ):
        self._model = model or "wayven-mock-v1"
        self._custom_response = custom_response
        self._should_fail = should_fail
        self._simulated_delay = simulated_delay

    @property
    def provider_name(self) -> str:
        return "mock"

    @property
    def model_name(self) -> str:
        return self._model

    async def generate_completion(
        self, request: AICompletionRequest
    ) -> AICompletionResponse:
        if self._simulated_delay > 0:
            await asyncio.sleep(self._simulated_delay)

        if self._should_fail:
            from app.ai.exceptions import AIProviderServiceError
            raise AIProviderServiceError(
                "Simulated mock AI provider failure.", provider=self.provider_name
            )

        if self._custom_response:
            response_text = self._custom_response
        else:
            # Determine response based on user input or general mock road-trip assistance
            prompt_content = request.prompt or ""
            if not prompt_content and request.messages:
                prompt_content = " ".join([m.content for m in request.messages])

            prompt_lower = prompt_content.lower()
            if "hotel" in prompt_lower or "stay" in prompt_lower:
                response_text = (
                    "Recommendation: Look for highway transit stays with gated parking "
                    "and 24-hour reception near major bypass exits."
                )
            elif "corridor" in prompt_lower or "route" in prompt_lower or "highway" in prompt_lower:
                response_text = (
                    "Highway Advisory: Monitor ghat section daylight timing and schedule "
                    "fuel pit-stops at company-owned COCO pumps every 150-200 km."
                )
            else:
                response_text = (
                    "Wayven AI Simulation: Processed road-trip inquiry deterministically in mock mode. "
                    "Zero external API tokens consumed."
                )

        est_tokens_in = max(1, len((request.prompt or "").split()))
        est_tokens_out = max(1, len(response_text.split()))

        return AICompletionResponse(
            text=response_text,
            provider=self.provider_name,
            model=self.model_name,
            finish_reason="stop",
            usage={
                "prompt_tokens": est_tokens_in,
                "completion_tokens": est_tokens_out,
                "total_tokens": est_tokens_in + est_tokens_out,
            },
            is_simulated=True,
        )

    async def check_health(self) -> AIProviderHealth:
        if self._should_fail:
            return AIProviderHealth(
                provider=self.provider_name,
                is_enabled=True,
                is_healthy=False,
                model=self.model_name,
                is_simulated=True,
                error="Mock provider configured to fail",
            )

        return AIProviderHealth(
            provider=self.provider_name,
            is_enabled=True,
            is_healthy=True,
            model=self.model_name,
            is_simulated=True,
            error=None,
        )

