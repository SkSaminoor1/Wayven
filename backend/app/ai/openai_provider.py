import asyncio
from typing import Optional, List, Dict, Any
import httpx
from app.ai.base import IAIProvider
from app.ai.schemas import (
    AICompletionRequest,
    AICompletionResponse,
    AIProviderHealth,
    AIMessageRole,
)
from app.ai.exceptions import (
    AIConfigurationError,
    AIAuthenticationError,
    AITimeoutError,
    AIProviderServiceError,
)


class OpenAIProvider(IAIProvider):
    """
    OpenAI API Adapter for Wayven.
    Connects to OpenAI Chat Completions API with strict token limits, timeout safety,
    and credential validation. Never leaks keys in errors or payloads.
    """

    DEFAULT_MODEL = "gpt-4o-mini"
    API_URL = "https://api.openai.com/v1/chat/completions"

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        timeout_seconds: float = 30.0,
        max_output_tokens: int = 800,
        client: Optional[httpx.AsyncClient] = None,
    ):
        self._api_key = api_key
        self._model = model or self.DEFAULT_MODEL
        self._timeout_seconds = timeout_seconds
        self._max_output_tokens = max_output_tokens
        self._client = client

    @property
    def provider_name(self) -> str:
        return "openai"

    @property
    def model_name(self) -> str:
        return self._model

    def _validate_credentials(self) -> None:
        if not self._api_key or not self._api_key.strip():
            raise AIConfigurationError(
                "OpenAI API key is missing or unconfigured.", provider=self.provider_name
            )

    def _format_messages(self, request: AICompletionRequest) -> List[Dict[str, str]]:
        messages: List[Dict[str, str]] = []

        if request.system_instruction:
            messages.append({"role": "system", "content": request.system_instruction})

        if request.messages:
            for msg in request.messages:
                messages.append({"role": msg.role.value, "content": msg.content})
        elif request.prompt:
            messages.append({"role": "user", "content": request.prompt})

        return messages

    async def generate_completion(
        self, request: AICompletionRequest
    ) -> AICompletionResponse:
        self._validate_credentials()

        payload: Dict[str, Any] = {
            "model": self._model,
            "messages": self._format_messages(request),
            "temperature": request.temperature,
            "max_tokens": request.max_tokens or self._max_output_tokens,
        }

        if request.stop:
            payload["stop"] = request.stop

        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

        async def _call(client: httpx.AsyncClient):
            return await client.post(
                self.API_URL,
                json=payload,
                headers=headers,
                timeout=self._timeout_seconds,
            )

        try:
            if self._client:
                response = await _call(self._client)
            else:
                async with httpx.AsyncClient() as client:
                    response = await _call(client)

            if response.status_code == 401:
                raise AIAuthenticationError(
                    "OpenAI authentication failed. Invalid API key provided.",
                    provider=self.provider_name,
                )

            if response.status_code >= 400:
                raise AIProviderServiceError(
                    f"OpenAI service returned error HTTP {response.status_code}: {response.text[:200]}",
                    provider=self.provider_name,
                )

            data = response.json()
            choice = data["choices"][0]
            text = choice["message"]["content"]
            finish_reason = choice.get("finish_reason", "stop")
            usage = data.get("usage", {})

            return AICompletionResponse(
                text=text,
                provider=self.provider_name,
                model=self._model,
                finish_reason=finish_reason,
                usage=usage,
                is_simulated=False,
            )

        except httpx.TimeoutException as exc:
            raise AITimeoutError(
                f"OpenAI request timed out after {self._timeout_seconds} seconds.",
                provider=self.provider_name,
            ) from exc
        except (AIConfigurationError, AIAuthenticationError, AIProviderServiceError, AITimeoutError):
            raise
        except Exception as exc:
            raise AIProviderServiceError(
                f"OpenAI provider encountered an unexpected error: {str(exc)}",
                provider=self.provider_name,
            ) from exc

    async def check_health(self) -> AIProviderHealth:
        if not self._api_key or not self._api_key.strip():
            return AIProviderHealth(
                provider=self.provider_name,
                is_enabled=True,
                is_healthy=False,
                model=self._model,
                is_simulated=False,
                error="OpenAI API key is missing or empty.",
            )

        # Health probe validates key syntax without making costly completions
        if not self._api_key.startswith("sk-") and len(self._api_key) < 15:
            return AIProviderHealth(
                provider=self.provider_name,
                is_enabled=True,
                is_healthy=False,
                model=self._model,
                is_simulated=False,
                error="OpenAI API key does not match expected format.",
            )

        return AIProviderHealth(
            provider=self.provider_name,
            is_enabled=True,
            is_healthy=True,
            model=self._model,
            is_simulated=False,
            error=None,
        )

