# backend/app/knowledge/ingestion/registry_crawler.py
"""Registry methodology crawler for Verra, Gold Standard, ICVCM."""
from typing import List, Optional
from datetime import datetime, timedelta
import httpx
from bs4 import BeautifulSoup
from app.knowledge.ingestion.base_crawler import (
    BaseKnowledgeCrawler,
    RawKnowledgeItem,
    ParsedKnowledge
)
from app.core.logging import logger

class RegistryMethodologyCrawler(BaseKnowledgeCrawler):
    """Crawl carbon registry methodology updates and documents."""

    source_name = "registry_methodology"
    source_type = "methodology"
    crawl_schedule = "0 2 * * *"  # Daily 2am

    # Registry URLs
    REGISTRIES = {
        "verra": {
            "base_url": "https://registry.verra.org",
            "methodology_url": "https://registry.verra.org/methodologies"
        },
        "gold_standard": {
            "base_url": "https://registry.goldstandard.org",
            "methodology_url": "https://registry.goldstandard.org/methodologies"
        },
        "icvcm": {
            "base_url": "https://icvcm.org",
            "methodology_url": "https://icvcm.org/methodologies"
        }
    }

    async def crawl(self, since: Optional[datetime] = None) -> List[RawKnowledgeItem]:
        """Fetch methodology updates from registries.

        Args:
            since: Only fetch updates after this date

        Returns:
            List of raw methodology documents
        """
        results = []

        for registry_name, config in self.REGISTRIES.items():
            try:
                methodology_items = await self._crawl_registry(registry_name, config)
                results.extend(methodology_items)
            except Exception as e:
                logger.error(f"[Registry] Error crawling {registry_name}: {e}")

        logger.info(f"[Registry] Fetched {len(results)} methodology updates")
        return results

    async def _crawl_registry(self, registry_name: str, config: dict) -> List[RawKnowledgeItem]:
        """Crawl specific registry."""
        items = []

        try:
            response = await self.client.get(config['methodology_url'])
            if response.status_code != 200:
                logger.warning(f"[{registry_name}] Failed to fetch methodologies")
                return items

            soup = BeautifulSoup(response.text, 'html.parser')

            # Find methodology documents/links
            # This varies by registry - skeleton implementation
            methodology_links = soup.select('a[href*="methodology"], .methodology-item')

            for link in methodology_links[:20]:  # Limit to 20 per registry
                href = link.get('href')
                title = link.get_text(strip=True)

                if href:
                    # Build full URL if relative
                    if href.startswith('/'):
                        href = config['base_url'] + href

                    # Fetch methodology content (skeleton - would need specific scraping)
                    content = await self._fetch_methodology_content(href, registry_name)

                    if content:
                        items.append(RawKnowledgeItem(
                            title=title,
                            content=content,
                            url=href,
                            metadata={'registry': registry_name, 'type': 'methodology'}
                        ))

        except Exception as e:
            logger.error(f"[{registry_name}] Error: {e}")

        return items

    async def _fetch_methodology_content(self, url: str, registry: str) -> Optional[str]:
        """Fetch full methodology document content."""
        try:
            response = await self.client.get(url)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')

                # Extract text content (simplified)
                # In production, would handle PDF downloads, etc.
                content_div = soup.find('div', class_='methodology-content')
                if content_div:
                    return content_div.get_text(strip=True, separator='\n')

                return soup.get_text(strip=True, separator='\n')

        except Exception as e:
            logger.error(f"[{registry}] Error fetching {url}: {e}")

        return None

    async def parse(self, raw: RawKnowledgeItem) -> ParsedKnowledge:
        """Parse registry methodology into knowledge."""
        registry = raw.metadata.get('registry', 'unknown')
        summary = self._generate_methodology_summary(raw.content, raw.title)

        return ParsedKnowledge(
            title=raw.title,
            content=raw.content,
            summary=summary,
            category='methodology',
            subcategory=registry,
            source_reliability=0.95,  # Registries are highly reliable
            metadata={
                'source_url': raw.url,
                'registry': registry,
                'document_type': 'methodology'
            }
        )

    def _generate_methodology_summary(self, content: str, title: str) -> str:
        """Generate methodology summary."""
        # Would use LLM in production
        words = content.split()
        if len(words) > 150:
            return ' '.join(words[:150]) + '...'
        return content[:500]
