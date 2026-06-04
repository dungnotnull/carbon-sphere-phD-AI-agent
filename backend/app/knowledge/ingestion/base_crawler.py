# backend/app/knowledge/ingestion/base_crawler.py
"""Base crawler class for all Knowledge Brain data sources."""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime
import httpx
from app.core.logging import logger

class RawKnowledgeItem:
    """Raw item fetched from a knowledge source."""
    def __init__(
        self,
        title: str,
        content: str,
        url: str,
        authors: Optional[List[str]] = None,
        published_date: Optional[datetime] = None,
        doi: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.title = title
        self.content = content
        self.url = url
        self.authors = authors or []
        self.published_date = published_date
        self.doi = doi
        self.metadata = metadata or {}


class ParsedKnowledge:
    """Parsed and validated knowledge item."""
    def __init__(
        self,
        title: str,
        content: str,
        summary: str,
        category: str,
        subcategory: Optional[str] = None,
        authors: Optional[List[str]] = None,
        doi: Optional[str] = None,
        source_reliability: float = 0.7,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.title = title
        self.content = content
        self.summary = summary
        self.category = category
        self.subcategory = subcategory
        self.authors = authors or []
        self.doi = doi
        self.source_reliability = source_reliability
        self.metadata = metadata or {}


class BaseKnowledgeCrawler(ABC):
    """Abstract base class for all Knowledge Brain crawlers."""

    source_name: str
    source_type: str  # "research", "methodology", "market", "regulatory"
    crawl_schedule: str  # cron expression

    def __init__(self):
        self.client = None
        self._init_client()

    def _init_client(self):
        """Initialize HTTP client."""
        self.client = httpx.AsyncClient(timeout=30.0)

    @abstractmethod
    async def crawl(self, since: Optional[datetime] = None) -> List[RawKnowledgeItem]:
        """Fetch new content since last crawl.

        Args:
            since: Only fetch items after this date

        Returns:
            List of raw knowledge items
        """
        pass

    @abstractmethod
    async def parse(self, raw: RawKnowledgeItem) -> ParsedKnowledge:
        """Parse raw content into structured knowledge.

        Args:
            raw: Raw knowledge item

        Returns:
            Parsed knowledge ready for indexing
        """
        pass

    async def validate(self, parsed: ParsedKnowledge) -> bool:
        """Validate knowledge entry meets quality thresholds.

        Args:
            parsed: Parsed knowledge item

        Returns:
            True if valid, False otherwise
        """
        # Basic validation
        if len(parsed.content) < 100:
            logger.warning(f"Content too short: {parsed.title}")
            return False

        if parsed.source_reliability < 0.5:
            logger.warning(f"Low source reliability: {parsed.source_reliability}")

        # Check for duplicates (via RAG system)
        from app.knowledge.learning.deduplicator import get_deduplicator
        deduplicator = get_deduplicator()
        is_duplicate = await deduplicator.is_duplicate(parsed.content)

        if is_duplicate:
            logger.info(f"Duplicate detected: {parsed.title}")
            return False

        return True

    async def run(self, since: Optional[datetime] = None) -> List[ParsedKnowledge]:
        """Run the full crawl pipeline.

        Args:
            since: Only fetch items after this date

        Returns:
            List of validated, parsed knowledge items
        """
        logger.info(f"[{self.source_name}] Starting crawl since {since}")

        # Fetch raw items
        raw_items = await self.crawl(since)
        logger.info(f"[{self.source_name}] Fetched {len(raw_items)} raw items")

        # Parse and validate
        validated_items = []
        for raw_item in raw_items:
            try:
                parsed = await self.parse(raw_item)
                if await self.validate(parsed):
                    validated_items.append(parsed)
            except Exception as e:
                logger.error(f"[{self.source_name}] Error parsing item: {e}")

        logger.info(f"[{self.source_name}] Validated {len(validated_items)} items")
        return validated_items

    async def close(self):
        """Close HTTP client."""
        if self.client:
            await self.client.aclose()
