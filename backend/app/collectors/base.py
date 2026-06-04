"""Base collector interface for registry data collection."""

from abc import ABC, abstractmethod
from typing import List
from app.schemas.collectors import ProjectRaw, CreditRecord, DocumentRef


class BaseCollector(ABC):
    """Abstract base class for registry collectors."""

    @property
    @abstractmethod
    def registry_name(self) -> str:
        """Registry identifier (e.g., 'verra', 'gold_standard')."""
        pass

    @property
    @abstractmethod
    def registry_id(self) -> int:
        """Registry ID in registries table."""
        pass

    @abstractmethod
    async def fetch_projects(self) -> List[ProjectRaw]:
        """Fetch all projects from the registry.

        Returns:
            List of raw project data from registry.
        """
        pass

    @abstractmethod
    async def fetch_credits(self, project_id: str) -> List[CreditRecord]:
        """Fetch credit history for a specific project.

        Args:
            project_id: Registry-specific project identifier

        Returns:
            List of credit transactions (issuances, retirements, cancellations).
        """
        pass

    @abstractmethod
    async def fetch_documents(self, project_id: str) -> List[DocumentRef]:
        """Fetch document references for a specific project.

        Args:
            project_id: Registry-specific project identifier

        Returns:
            List of document references with URLs.
        """
        pass
