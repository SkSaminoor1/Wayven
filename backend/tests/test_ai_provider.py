import pytest
import httpx
from unittest.mock import AsyncMock, patch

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
    AIConfigurationError,
    AIAuthenticationError,
    AITimeoutError,
    AIProviderServiceError,
)
from app.ai.mock_provider import MockAIProvider
from app.ai.openai_provider import OpenAIProvider
from app.ai.gemini_provider import GeminiProvider
from app.ai.factory import AIProviderFactory


# ==============================================================================
# 1. Mock Provider Tests
# ==============================================================================

@pytest.mark.asyncio
async def test_mock_provider_default_completion():
    provider = MockAIProvider()
    assert provider.provider_name == "mock"
    assert provider.model_name == "wayven-mock-v1"

    req = AICompletionRequest(prompt="Tell me about the Mumbai to Goa route")
    res = await provider.generate_completion(req)

    assert isinstance(res, AICompletionResponse)
    assert res.provider == "mock"
    assert res.is_simulated is True
    assert "ghat" in res.text.lower() or "highway" in res.text.lower()
    assert res.usage["total_tokens"] > 0


@pytest.mark.asyncio
async def test_mock_provider_custom_response():
    custom_msg = "Custom simulated AI road-trip plan for testing."
    provider = MockAIProvider(model="custom-mock-v2", custom_response=custom_msg)
    assert provider.model_name == "custom-mock-v2"

    req = AICompletionRequest(prompt="Anything")
    res = await provider.generate_completion(req)

    assert res.text == custom_msg
    assert res.model == "custom-mock-v2"


@pytest.mark.asyncio
async def test_mock_provider_health_check():
    provider = MockAIProvider()
    health = await provider.check_health()

    assert isinstance(health, AIProviderHealth)
    assert health.is_healthy is True
    assert health.provider == "mock"
    assert health.is_simulated is True
    assert health.error is None


@pytest.mark.asyncio
async def test_mock_provider_simulated_failure():
    provider = MockAIProvider(should_fail=True)

    with pytest.raises(AIProviderServiceError) as exc_info:
        await provider.generate_completion(AICompletionRequest(prompt="test"))
    assert exc_info.value.provider == "mock"

    health = await provider.check_health()
    assert health.is_healthy is False
    assert "fail" in health.error.lower()


# ==============================================================================
# 2. Provider Selection & Factory Resolution Tests
# ==============================================================================

def test_factory_resolves_mock_by_default():
    provider = AIProviderFactory.get_provider("mock")
    assert isinstance(provider, MockAIProvider)
    assert provider.provider_name == "mock"


def test_factory_resolves_openai_with_key():
    provider = AIProviderFactory.get_provider("openai", api_key="sk-test-mock-openai-key-valid-syntax")
    assert isinstance(provider, OpenAIProvider)
    assert provider.provider_name == "openai"


def test_factory_resolves_gemini_with_key():
    provider = AIProviderFactory.get_provider("gemini", api_key="AIzaSyTestMockGeminiApiKeyValidSyntax")
    assert isinstance(provider, GeminiProvider)
    assert provider.provider_name == "gemini"


def test_factory_rejects_unsupported_provider():
    with pytest.raises(AIConfigurationError) as exc_info:
        AIProviderFactory.get_provider("unsupported_claude_clone")
    assert "unsupported ai provider" in str(exc_info.value).lower()


# ==============================================================================
# 3. Missing Credentials & Validation Tests
# ==============================================================================

def test_factory_rejects_openai_without_credentials():
    with pytest.raises(AIConfigurationError) as exc_info:
        AIProviderFactory.get_provider("openai", api_key="")
    assert "OPENAI_API_KEY is not configured" in str(exc_info.value)


def test_factory_rejects_gemini_without_credentials():
    with pytest.raises(AIConfigurationError) as exc_info:
        AIProviderFactory.get_provider("gemini", api_key="")
    assert "GEMINI_API_KEY is not configured" in str(exc_info.value)


@pytest.mark.asyncio
async def test_openai_health_detects_missing_or_malformed_key():
    provider_missing = OpenAIProvider(api_key=None)
    health = await provider_missing.check_health()
    assert health.is_healthy is False
    assert "missing" in health.error.lower()

    provider_malformed = OpenAIProvider(api_key="too-short")
    health_malformed = await provider_malformed.check_health()
    assert health_malformed.is_healthy is False
    assert "format" in health_malformed.error.lower()


@pytest.mark.asyncio
async def test_gemini_health_detects_missing_or_malformed_key():
    provider_missing = GeminiProvider(api_key=None)
    health = await provider_missing.check_health()
    assert health.is_healthy is False
    assert "missing" in health.error.lower()

    provider_malformed = GeminiProvider(api_key="short")
    health_malformed = await provider_malformed.check_health()
    assert health_malformed.is_healthy is False
    assert "malformed" in health_malformed.error.lower()


# ==============================================================================
# 4. OpenAI Adapter: Mocked Network, Auth & Failure Tests
# ==============================================================================

@pytest.mark.asyncio
async def test_openai_completion_success_mocked_http():
    mock_payload = {
        "id": "chatcmpl-mock",
        "object": "chat.completion",
        "choices": [
            {
                "message": {"role": "assistant", "content": "Pack extra chain lube for Western Ghats."},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 12, "completion_tokens": 10, "total_tokens": 22},
    }

    mock_response = httpx.Response(
        status_code=200,
        json=mock_payload,
        request=httpx.Request("POST", OpenAIProvider.API_URL),
    )

    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.post.return_value = mock_response

    provider = OpenAIProvider(api_key="sk-mock-valid-key", client=mock_client)
    res = await provider.generate_completion(AICompletionRequest(prompt="Any tips for ghat ride?"))

    assert res.text == "Pack extra chain lube for Western Ghats."
    assert res.provider == "openai"
    assert res.usage["total_tokens"] == 22


@pytest.mark.asyncio
async def test_openai_authentication_failure():
    mock_response = httpx.Response(
        status_code=401,
        json={"error": {"message": "Invalid API key"}},
        request=httpx.Request("POST", OpenAIProvider.API_URL),
    )

    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.post.return_value = mock_response

    provider = OpenAIProvider(api_key="sk-invalid-key", client=mock_client)

    with pytest.raises(AIAuthenticationError) as exc_info:
        await provider.generate_completion(AICompletionRequest(prompt="Test"))
    assert exc_info.value.provider == "openai"


@pytest.mark.asyncio
async def test_openai_timeout_handling():
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.post.side_effect = httpx.TimeoutException("Connection timed out")

    provider = OpenAIProvider(api_key="sk-mock-valid-key", timeout_seconds=5.0, client=mock_client)

    with pytest.raises(AITimeoutError) as exc_info:
        await provider.generate_completion(AICompletionRequest(prompt="Test"))
    assert "timed out after 5.0 seconds" in str(exc_info.value)


# ==============================================================================
# 5. Gemini Adapter: Mocked Network, Auth & Failure Tests
# ==============================================================================

@pytest.mark.asyncio
async def test_gemini_completion_success_mocked_http():
    mock_payload = {
        "candidates": [
            {
                "content": {
                    "parts": [{"text": "Stop at Chiplun for fresh river views and fuel."}],
                    "role": "model",
                },
                "finishReason": "STOP",
            }
        ],
        "usageMetadata": {
            "promptTokenCount": 15,
            "candidatesTokenCount": 10,
            "totalTokenCount": 25,
        },
    }

    mock_response = httpx.Response(
        status_code=200,
        json=mock_payload,
        request=httpx.Request("POST", GeminiProvider.BASE_URL),
    )

    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.post.return_value = mock_response

    provider = GeminiProvider(api_key="AIzaSyMockValidGeminiKey", client=mock_client)
    res = await provider.generate_completion(AICompletionRequest(prompt="Recommend a stop"))

    assert res.text == "Stop at Chiplun for fresh river views and fuel."
    assert res.provider == "gemini"
    assert res.usage["total_tokens"] == 25


@pytest.mark.asyncio
async def test_gemini_authentication_failure():
    mock_response = httpx.Response(
        status_code=400,
        text="API_KEY_INVALID: The provided API key is not valid.",
        request=httpx.Request("POST", GeminiProvider.BASE_URL),
    )

    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.post.return_value = mock_response

    provider = GeminiProvider(api_key="AIzaSyInvalidKey", client=mock_client)

    with pytest.raises(AIAuthenticationError) as exc_info:
        await provider.generate_completion(AICompletionRequest(prompt="Test"))
    assert exc_info.value.provider == "gemini"


@pytest.mark.asyncio
async def test_gemini_timeout_handling():
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.post.side_effect = httpx.TimeoutException("Read timeout occurred")

    provider = GeminiProvider(api_key="AIzaSyMockValidGeminiKey", timeout_seconds=10.0, client=mock_client)

    with pytest.raises(AITimeoutError) as exc_info:
        await provider.generate_completion(AICompletionRequest(prompt="Test"))
    assert "timed out after 10.0 seconds" in str(exc_info.value)

