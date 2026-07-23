"""Thin wrapper around LiteLLM: the "no hardcoded provider list" layer (PRD 6.3).

Every configured ModelProviderConfig carries a LiteLLM `provider/model` string
plus optional api_base/api_key, so adding Anthropic, OpenAI, Google, Mistral,
a local Ollama model, or any OpenAI-compatible custom endpoint is a config
row, not a code change.
"""

import json
from dataclasses import dataclass

import litellm
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.security import decrypt_secret
from app.models.provider import ModelProviderConfig


@dataclass
class LLMCallResult:
    content: str
    model: str


class LLMCallError(RuntimeError):
    """Raised after retries are exhausted for a given provider."""


def _provider_kwargs(provider: ModelProviderConfig) -> dict:
    kwargs: dict = {"model": provider.litellm_model}
    if provider.api_base:
        kwargs["api_base"] = provider.api_base
    if provider.encrypted_api_key:
        kwargs["api_key"] = decrypt_secret(provider.encrypted_api_key)
    return kwargs


@retry(reraise=True, stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
async def complete(
    provider: ModelProviderConfig,
    messages: list[dict],
    *,
    json_mode: bool = False,
    temperature: float = 0.2,
    timeout: int = 120,
) -> LLMCallResult:
    kwargs = _provider_kwargs(provider)
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    try:
        response = await litellm.acompletion(
            messages=messages, temperature=temperature, timeout=timeout, **kwargs
        )
    except Exception as exc:  # noqa: BLE001 - surfaced as a typed connector error
        raise LLMCallError(f"{provider.name} ({provider.litellm_model}) call failed: {exc}") from exc
    content = response.choices[0].message.content or ""
    return LLMCallResult(content=content, model=provider.litellm_model)


async def complete_json(
    provider: ModelProviderConfig, messages: list[dict], *, temperature: float = 0.0
) -> dict:
    result = await complete(provider, messages, json_mode=True, temperature=temperature)
    try:
        return json.loads(result.content)
    except json.JSONDecodeError as exc:
        raise LLMCallError(
            f"{provider.name} returned non-JSON content in json_mode: {result.content[:200]!r}"
        ) from exc


@retry(reraise=True, stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
async def embed(model: str, texts: list[str], *, api_key: str | None = None) -> list[list[float]]:
    kwargs: dict = {}
    if api_key:
        kwargs["api_key"] = api_key
    try:
        response = await litellm.aembedding(model=model, input=texts, **kwargs)
    except Exception as exc:  # noqa: BLE001
        raise LLMCallError(f"embedding call to {model} failed: {exc}") from exc
    return [item["embedding"] for item in response["data"]]
