"""Provider-independent LLM invocation service with usage tracking and safe fallback."""
import time
from dataclasses import dataclass

import httpx
from django.conf import settings

from apps.ai_engine.models import AIProviderConfiguration, AIUsageRecord


@dataclass
class LLMResponse:
    content: str
    provider: str
    model_name: str
    prompt_tokens: int
    completion_tokens: int
    used_live_provider: bool


def get_active_ai_config(organization=None) -> dict:
    """Resolve active AI configuration from DB or environment settings."""
    cfg = None
    if organization:
        cfg = AIProviderConfiguration.objects.filter(organization=organization, is_active=True).first()
    if not cfg:
        cfg = AIProviderConfiguration.objects.filter(organization__isnull=True, is_active=True).first()

    if cfg:
        return {
            "provider": cfg.provider,
            "model_name": cfg.model_name,
            "embedding_model": cfg.embedding_model,
            "api_endpoint": cfg.api_endpoint,
            "api_key": cfg.api_key_encrypted or getattr(settings, "AI_API_KEY", ""),
            "max_tokens": cfg.max_tokens,
            "temperature": cfg.temperature,
            "timeout": cfg.timeout_seconds,
        }

    return {
        "provider": getattr(settings, "AI_PROVIDER", "openai"),
        "model_name": getattr(settings, "AI_MODEL_NAME", "gpt-4o-mini"),
        "embedding_model": getattr(settings, "AI_EMBEDDING_MODEL", "text-embedding-3-small"),
        "api_endpoint": getattr(settings, "AI_API_BASE_URL", ""),
        "api_key": getattr(settings, "AI_API_KEY", ""),
        "max_tokens": getattr(settings, "AI_MAX_TOKENS", 2048),
        "temperature": getattr(settings, "AI_TEMPERATURE", 0.2),
        "timeout": getattr(settings, "AI_REQUEST_TIMEOUT", 60),
    }


def invoke_llm(
    system_prompt: str,
    user_prompt: str,
    user=None,
    organization=None,
    operation: str = "qa",
    fallback_text: str | None = None,
) -> LLMResponse:
    """
    Call the configured LLM provider.
    If API credentials are missing and `fallback_text` is provided (for deterministic local
    extractive mode / tests), returns the grounded extractive output clearly tagged.
    """
    cfg = get_active_ai_config(organization=organization)
    provider = cfg["provider"].lower()
    api_key = (cfg.get("api_key") or "").strip()
    start = time.monotonic()

    if api_key and provider in ("openai", "custom"):
        base_url = (cfg.get("api_endpoint") or "https://api.openai.com/v1").rstrip("/")
        try:
            resp = httpx.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": cfg["model_name"],
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "max_tokens": cfg["max_tokens"],
                    "temperature": cfg["temperature"],
                },
                timeout=cfg["timeout"],
            )
            resp.raise_for_status()
            data = resp.json()
            text = data["choices"][0]["message"]["content"]
            usage = data.get("usage", {})
            pt = int(usage.get("prompt_tokens", 0))
            ct = int(usage.get("completion_tokens", 0))
            latency = int((time.monotonic() - start) * 1000)
            AIUsageRecord.objects.create(
                user=user,
                organization=organization,
                operation=operation,
                provider=provider,
                model_name=cfg["model_name"],
                prompt_tokens=pt,
                completion_tokens=ct,
                total_tokens=pt + ct,
                latency_ms=latency,
                succeeded=True,
            )
            return LLMResponse(
                content=text,
                provider=provider,
                model_name=cfg["model_name"],
                prompt_tokens=pt,
                completion_tokens=ct,
                used_live_provider=True,
            )
        except Exception as exc:
            latency = int((time.monotonic() - start) * 1000)
            AIUsageRecord.objects.create(
                user=user,
                organization=organization,
                operation=operation,
                provider=provider,
                model_name=cfg["model_name"],
                latency_ms=latency,
                succeeded=False,
                error_message=str(exc),
            )
            if fallback_text is None:
                raise

    if fallback_text is not None:
        pt = len(user_prompt.split())
        ct = len(fallback_text.split())
        AIUsageRecord.objects.create(
            user=user,
            organization=organization,
            operation=operation,
            provider="extractive_local",
            model_name="grounded-extractive-v1",
            prompt_tokens=pt,
            completion_tokens=ct,
            total_tokens=pt + ct,
            latency_ms=int((time.monotonic() - start) * 1000),
            succeeded=True,
        )
        return LLMResponse(
            content=fallback_text,
            provider="extractive_local",
            model_name="grounded-extractive-v1",
            prompt_tokens=pt,
            completion_tokens=ct,
            used_live_provider=False,
        )

    raise RuntimeError(
        "AI provider credentials are not configured. Set AI_API_KEY in environment or System Administration."
    )
