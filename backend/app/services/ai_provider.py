from typing import Any

import httpx
from fastapi import HTTPException, status

from app.core.config import get_settings


class AIProviderError(RuntimeError):
    pass


class AIProviderTimeout(AIProviderError):
    pass


class AIProviderRateLimit(AIProviderError):
    pass


class OpenAICompatibleProvider:
    def __init__(self) -> None:
        settings = get_settings()
        self.provider = settings.llm_provider
        self.api_key = settings.llm_api_key
        self.model = settings.llm_model
        self.base_url = settings.llm_base_url.rstrip("/")
        self.timeout = settings.llm_timeout_seconds

    def status(self) -> dict[str, object]:
        configured = bool(self.api_key)
        return {
            "configured": configured,
            "provider": self.provider,
            "model": self.model,
            "message": (
                "AI Chat Buddy is ready."
                if configured
                else "AI Chat Buddy is not configured. Set LLM_API_KEY and restart the backend."
            ),
        }

    async def generate(self, messages: list[dict[str, str]]) -> str:
        if not self.api_key:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI Chat Buddy is not configured. Set LLM_API_KEY in the backend environment.",
            )
        if self.provider != "openai":
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"The '{self.provider}' AI provider is not implemented yet. Use LLM_PROVIDER=openai.",
            )

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.3,
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
        except httpx.TimeoutException:
            raise AIProviderTimeout("The AI provider timed out. Please try again.") from None
        except httpx.RequestError as exc:
            raise AIProviderError("The AI provider could not be reached.") from exc

        if response.status_code == 429:
            raise AIProviderRateLimit("The AI provider is rate-limited. Please wait and try again.")
        if response.status_code >= 400:
            raise AIProviderError(
                f"The AI provider returned an error (HTTP {response.status_code})."
            )
        try:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError, ValueError):
            raise AIProviderError("The AI provider returned an unexpected response.") from None
        if not isinstance(content, str) or not content.strip():
            raise AIProviderError("The AI provider returned an empty response.")
        return content.strip()


def get_ai_provider() -> OpenAICompatibleProvider:
    return OpenAICompatibleProvider()
