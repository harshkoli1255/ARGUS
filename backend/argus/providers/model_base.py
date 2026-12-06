"""Abstract ModelProvider interface for structured AI inference."""

from abc import ABC, abstractmethod
from typing import TypeVar

from pydantic import BaseModel

from argus.schemas.inspection import RuntimeMetadata

T = TypeVar("T", bound=BaseModel)


class ModelProviderUnavailableError(RuntimeError):
    """Raised when the model provider is not configured (e.g., missing API key)."""


class ModelInvocationError(RuntimeError):
    """Raised when a model invocation fails after bounded retries."""


class ModelStatus(BaseModel):
    """Honest runtime availability status for a model provider."""

    provider_name: str
    model_name: str
    configured: bool
    reason: str


class ModelProvider(ABC):
    """Abstraction over multimodal/LLM backends."""

    @abstractmethod
    def status(self) -> ModelStatus:
        """Report whether the provider is configured and ready."""

    @abstractmethod
    def generate_structured(
        self,
        prompt: str,
        response_schema: type[T],
        system_instruction: str | None = None,
    ) -> tuple[T, RuntimeMetadata]:
        """Generate a schema-validated response with usage and latency telemetry."""
