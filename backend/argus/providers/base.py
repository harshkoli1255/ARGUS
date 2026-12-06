"""Abstract ProjectContextProvider interface decoupling ARGUS from record sources."""

from abc import ABC, abstractmethod

from argus.schemas.domain import Project, ProjectContextBundle


class ProjectNotFoundError(LookupError):
    """Raised when a requested project ID does not exist in the context provider."""


class ProjectContextProvider(ABC):
    """Interface for retrieving construction project records.

    Phase 0 uses LocalProjectContextProvider over synthetic JSON fixtures.
    Future Amber integration will implement this interface via authorized Kaya APIs.
    """

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Human-readable identifier for this provider implementation."""

    @abstractmethod
    def list_projects(self) -> list[Project]:
        """Return all available projects."""

    @abstractmethod
    def get_project_context(
        self,
        project_id: str,
        asset_tag: str | None = None,
        location_code: str | None = None,
    ) -> ProjectContextBundle:
        """Return project context, optionally filtered by asset tag or location marker/ID."""
