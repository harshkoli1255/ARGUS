"""Configurable Google Gemini ModelProvider using the official google-genai SDK."""

import time
from typing import TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel

from argus.core.config import Settings
from argus.providers.model_base import (
    ModelInvocationError,
    ModelProvider,
    ModelProviderUnavailableError,
    ModelStatus,
)
from argus.schemas.inspection import RuntimeMetadata

T = TypeVar("T", bound=BaseModel)

# Current Google Gemini API standard paid-tier rates (USD per 1M tokens); actual billing depends on tier.
_ESTIMATED_RATES_PER_1M: dict[str, tuple[float, float]] = {
    "gemini-2.5-flash": (0.30, 2.50),
    "gemini-2.5-pro": (1.25, 10.00),
}


def estimate_cost_usd(model_name: str, input_tokens: int, output_tokens: int) -> float:
    """Estimate USD cost from token counts using documented reference rates."""
    in_rate, out_rate = _ESTIMATED_RATES_PER_1M.get(model_name, (0.15, 0.60))
    cost = (input_tokens / 1_000_000.0) * in_rate + (output_tokens / 1_000_000.0) * out_rate
    return round(cost, 8)


class GeminiModelProvider(ModelProvider):
    """Official google-genai SDK wrapper with bounded retries, timeouts, and telemetry."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client: genai.Client | None = None
        if settings.gemini_configured:
            self._client = genai.Client(
                api_key=settings.gemini_api_key,
                http_options=types.HttpOptions(
                    timeout=int(settings.gemini_timeout_seconds * 1000)
                ),
            )

    def status(self) -> ModelStatus:
        if not self._settings.gemini_configured:
            return ModelStatus(
                provider_name="google-genai",
                model_name=self._settings.gemini_model,
                configured=False,
                reason="GEMINI_API_KEY is not set in environment or .env.",
            )
        return ModelStatus(
            provider_name="google-genai",
            model_name=self._settings.gemini_model,
            configured=True,
            reason="API key configured; ready for live requests.",
        )

    def generate_structured(
        self,
        prompt: str,
        response_schema: type[T],
        system_instruction: str | None = None,
    ) -> tuple[T, RuntimeMetadata]:
        if self._client is None:
            raise ModelProviderUnavailableError(
                "GeminiModelProvider cannot execute: GEMINI_API_KEY is not configured."
            )

        last_exc: Exception | None = None
        max_attempts = 1 + max(0, self._settings.gemini_max_retries)

        for attempt in range(1, max_attempts + 1):
            start = time.perf_counter()
            try:
                config = types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=response_schema,
                    system_instruction=system_instruction,
                )
                response = self._client.models.generate_content(
                    model=self._settings.gemini_model,
                    contents=prompt,
                    config=config,
                )
                latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
                parsed = response_schema.model_validate_json(response.text or "")

                usage = getattr(response, "usage_metadata", None)
                in_tokens = int(getattr(usage, "prompt_token_count", 0) or 0)
                out_tokens = int(getattr(usage, "candidates_token_count", 0) or 0)

                meta = RuntimeMetadata(
                    model_name=self._settings.gemini_model,
                    latency_ms=latency_ms,
                    input_tokens=in_tokens,
                    output_tokens=out_tokens,
                    estimated_cost_usd=estimate_cost_usd(
                        self._settings.gemini_model, in_tokens, out_tokens
                    ),
                )
                return parsed, meta
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                if attempt >= max_attempts:
                    break

        raise ModelInvocationError(
            f"Gemini invocation failed after {max_attempts} attempt(s): {last_exc}"
        ) from last_exc
