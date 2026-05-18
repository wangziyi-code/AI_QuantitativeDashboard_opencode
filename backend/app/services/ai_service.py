"""Multi-provider AI service.

Supports: OpenAI, Anthropic, and custom API endpoints.
All providers implement the same interface so the rest of the codebase
is model-agnostic.

Usage:
    service = AIService()
    response = await service.generate("Summarize this market data...")
    async for chunk in service.stream("Explain this strategy..."):
        print(chunk, end="")
"""

import json
import logging
from abc import ABC, abstractmethod
from typing import Any, AsyncIterator, Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


class LLMProvider(ABC):
    """Base class for all LLM providers."""

    @abstractmethod
    async def generate(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        """Generate a complete response (non-streaming)."""
        ...

    @abstractmethod
    async def stream(self, messages: list[dict[str, str]], **kwargs: Any) -> AsyncIterator[str]:
        """Stream response tokens."""
        ...


class OpenAIProvider(LLMProvider):
    """OpenAI / Azure OpenAI / compatible endpoint."""

    def __init__(self) -> None:
        from openai import AsyncOpenAI

        self.client = AsyncOpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_API_BASE,
        )
        self.model = settings.OPENAI_MODEL

    async def generate(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            **kwargs,
        )
        return response.choices[0].message.content or ""

    async def stream(self, messages: list[dict[str, str]], **kwargs: Any) -> AsyncIterator[str]:
        stream = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            stream=True,
            **kwargs,
        )
        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content


class AnthropicProvider(LLMProvider):
    """Anthropic Claude models."""

    def __init__(self) -> None:
        from anthropic import AsyncAnthropic

        self.client = AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        self.model = settings.ANTHROPIC_MODEL

    async def generate(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        # Convert OpenAI-style messages to Anthropic format
        system_msg = ""
        anthropic_msgs = []
        for m in messages:
            if m["role"] == "system":
                system_msg = m["content"]
            else:
                anthropic_msgs.append(m)

        response = await self.client.messages.create(
            model=self.model,
            max_tokens=kwargs.pop("max_tokens", 4096),
            system=system_msg,
            messages=anthropic_msgs,
            **kwargs,
        )
        return response.content[0].text

    async def stream(self, messages: list[dict[str, str]], **kwargs: Any) -> AsyncIterator[str]:
        system_msg = ""
        anthropic_msgs = []
        for m in messages:
            if m["role"] == "system":
                system_msg = m["content"]
            else:
                anthropic_msgs.append(m)

        async with self.client.messages.stream(
            model=self.model,
            max_tokens=kwargs.pop("max_tokens", 4096),
            system=system_msg,
            messages=anthropic_msgs,
            **kwargs,
        ) as stream:
            async for text in stream.text_stream:
                yield text


class CustomAPIProvider(LLMProvider):
    """Generic API provider for enterprise private models.

    Assumes an OpenAI-compatible chat completions endpoint.
    """

    def __init__(self) -> None:
        from openai import AsyncOpenAI

        self.client = AsyncOpenAI(
            api_key=settings.CUSTOM_LLM_API_KEY,
            base_url=settings.CUSTOM_LLM_API_URL,
        )
        self.model = settings.CUSTOM_LLM_MODEL or "default"

    async def generate(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            **kwargs,
        )
        return response.choices[0].message.content or ""

    async def stream(self, messages: list[dict[str, str]], **kwargs: Any) -> AsyncIterator[str]:
        stream = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            stream=True,
            **kwargs,
        )
        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content


# ── Provider factory ──

def _create_provider() -> LLMProvider:
    """Instantiate the configured LLM provider."""
    provider_map = {
        "openai": OpenAIProvider,
        "anthropic": AnthropicProvider,
        "custom": CustomAPIProvider,
    }
    provider_cls = provider_map.get(settings.LLM_PROVIDER)
    if provider_cls is None:
        raise ValueError(f"Unknown LLM_PROVIDER: {settings.LLM_PROVIDER}. Choose from: {list(provider_map)}")
    return provider_cls()


class AIService:
    """High-level AI service used by all agents and RAG.

    Delegates to the configured LLM provider.
    Handles JSON output parsing, disclaimer injection, and logging.
    """

    DISCLAIMER = "本内容仅供内部研究和风险管理参考，不构成交易指令。"
    BLOCKED_KEYWORDS = ["买入指令", "卖出指令", "交易指令", "立即买入", "立即卖出"]

    def __init__(self) -> None:
        self._provider: Optional[LLMProvider] = None

    @property
    def provider(self) -> LLMProvider:
        if self._provider is None:
            self._provider = _create_provider()
        return self._provider

    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        output_schema: dict | None = None,
        temperature: float = 0.3,
    ) -> dict[str, Any]:
        """Generate a structured response from the LLM.

        Always returns a dict with at minimum: summary, risks, disclaimer.
        If output_schema is provided, instructs the LLM to output matching JSON.
        """
        messages: list[dict[str, str]] = []

        system_content = system_prompt or "You are a helpful AI assistant for quantitative research."
        if output_schema:
            system_content += f"\n\nYou MUST respond with valid JSON matching this schema:\n{json.dumps(output_schema, ensure_ascii=False, indent=2)}"
        system_content += f"\n\nAlways include a 'disclaimer' field with exactly: {self.DISCLAIMER}"
        system_content += "\nNever generate trade instructions or buy/sell signals."

        messages.append({"role": "system", "content": system_content})
        messages.append({"role": "user", "content": prompt})

        raw = await self.provider.generate(messages, temperature=temperature)
        return self._parse_response(raw)

    async def stream(self, prompt: str, system_prompt: str | None = None, temperature: float = 0.3) -> AsyncIterator[str]:
        """Stream response tokens from the LLM."""
        messages: list[dict[str, str]] = []
        system_content = system_prompt or "You are a helpful AI assistant for quantitative research."
        system_content += f"\n\nAlways end with: {self.DISCLAIMER}"
        system_content += "\nNever generate trade instructions or buy/sell signals."

        messages.append({"role": "system", "content": system_content})
        messages.append({"role": "user", "content": prompt})

        async for chunk in self.provider.stream(messages, temperature=temperature):
            yield chunk

    def _parse_response(self, raw: str) -> dict[str, Any]:
        """Try to parse LLM output as JSON; fall back to plain-text wrapper."""
        # Try to extract JSON from markdown code blocks
        text = raw.strip()
        if text.startswith("```json"):
            text = text[len("```json"):]
        if text.startswith("```"):
            text = text[len("```"):]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()

        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                parsed.setdefault("disclaimer", self.DISCLAIMER)
                return parsed
        except json.JSONDecodeError:
            pass

        # Fallback: wrap plain text in standard structure
        return {
            "summary": raw,
            "reasoning": [],
            "risks": [],
            "citations": [],
            "confidence": 0.5,
            "disclaimer": self.DISCLAIMER,
        }


# Singleton instance
ai_service = AIService()
