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


class GeminiProvider(IAIProvider):
    """
    Google Gemini API Adapter for Wayven.
    Connects to Google Generative Language API with strict token limits, timeout safety,
    and credential validation.
    """

    DEFAULT_MODEL = "gemini-1.5-flash"
    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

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
        return "gemini"

    @property
    def model_name(self) -> str:
        return self._model

    def _validate_credentials(self) -> None:
        if not self._api_key or not self._api_key.strip():
            raise AIConfigurationError(
                "Gemini API key is missing or unconfigured.", provider=self.provider_name
            )

    def _format_contents(self, request: AICompletionRequest) -> List[Dict[str, Any]]:
        contents: List[Dict[str, Any]] = []

        if request.messages:
            for msg in request.messages:
                # Gemini roles: "user" or "model"
                gemini_role = "model" if msg.role == AIMessageRole.ASSISTANT else "user"
                contents.append({
                    "role": gemini_role,
                    "parts": [{"text": msg.content}]
                })
        elif request.prompt:
            contents.append({
                "role": "user",
                "parts": [{"text": request.prompt}]
            })

        return contents

    async def generate_completion(
        self, request: AICompletionRequest
    ) -> AICompletionResponse:
        self._validate_credentials()

        url = f"{self.BASE_URL}/{self._model}:generateContent?key={self._api_key}"

        generation_config: Dict[str, Any] = {
            "temperature": request.temperature,
            "maxOutputTokens": request.max_tokens or self._max_output_tokens,
        }
        if request.stop:
            generation_config["stopSequences"] = request.stop

        payload: Dict[str, Any] = {
            "contents": self._format_contents(request),
            "generationConfig": generation_config,
        }

        if request.system_instruction:
            payload["systemInstruction"] = {
                "parts": [{"text": request.system_instruction}]
            }

        headers = {
            "Content-Type": "application/json",
        }

        async def _call(client: httpx.AsyncClient):
            return await client.post(
                url,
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

            if response.status_code in (400, 403):
                # Check for invalid key
                err_body = response.text.lower()
                if "api_key" in err_body or "invalid" in err_body or "permission" in err_body:
                    raise AIAuthenticationError(
                        "Gemini authentication failed. Invalid API key or permission denied.",
                        provider=self.provider_name,
                    )
                raise AIProviderServiceError(
                    f"Gemini service rejected request HTTP {response.status_code}: {response.text[:200]}",
                    provider=self.provider_name,
                )

            if response.status_code >= 400:
                raise AIProviderServiceError(
                    f"Gemini service returned error HTTP {response.status_code}: {response.text[:200]}",
                    provider=self.provider_name,
                )

            data = response.json()
            candidates = data.get("candidates", [])
            if not candidates:
                raise AIProviderServiceError(
                    "Gemini returned empty candidate list.", provider=self.provider_name
                )

            candidate = candidates[0]
            parts = candidate.get("content", {}).get("parts", [])
            text = "".join([p.get("text", "") for p in parts])
            finish_reason = candidate.get("finishReason", "STOP")
            usage_metadata = data.get("usageMetadata", {})

            return AICompletionResponse(
                text=text,
                provider=self.provider_name,
                model=self._model,
                finish_reason=finish_reason,
                usage={
                    "prompt_tokens": usage_metadata.get("promptTokenCount", 0),
                    "completion_tokens": usage_metadata.get("candidatesTokenCount", 0),
                    "total_tokens": usage_metadata.get("totalTokenCount", 0),
                },
                is_simulated=False,
            )

        except httpx.TimeoutException as exc:
            raise AITimeoutError(
                f"Gemini request timed out after {self._timeout_seconds} seconds.",
                provider=self.provider_name,
            ) from exc
        except (AIConfigurationError, AIAuthenticationError, AIProviderServiceError, AITimeoutError):
            raise
        except Exception as exc:
            raise AIProviderServiceError(
                f"Gemini provider encountered an unexpected error: {str(exc)}",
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
                error="Gemini API key is missing or empty.",
            )

        # Basic key length validation
        if len(self._api_key.strip()) < 15:
            return AIProviderHealth(
                provider=self.provider_name,
                is_enabled=True,
                is_healthy=False,
                model=self._model,
                is_simulated=False,
                error="Gemini API key appears malformed.",
            )

        return AIProviderHealth(
            provider=self.provider_name,
            is_enabled=True,
            is_healthy=True,
            model=self._model,
            is_simulated=False,
            error=None,
        )

