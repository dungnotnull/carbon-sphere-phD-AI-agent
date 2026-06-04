# backend/app/knowledge/ingestion/market_crawler.py
"""Market intelligence crawler for Carbon Pulse and similar sources."""
from typing import List, Optional
from datetime import datetime, timedelta
import httpx
import feedparser
from app.knowledge.ingestion.base_crawler import (
    BaseKnowledgeCrawler,
    RawKnowledgeItem,
    ParsedKnowledge
)
from app.core.logging import logger

class MarketCrawler(BaseKnowledgeCrawler):
    """Crawl market intelligence from Carbon Pulse and similar sources."""

    source_name = "market_intelligence"
    source_type = "market"
    crawl_schedule = "0 6 * * *"  # Daily 6am

    # Market intelligence RSS feeds
    RSS_FEEDS = [
        "https://carbon-pulse.com/feed",  # Carbon Pulse (primary)
        "https://ecosystemmarketplace.com/feed",  # Ecosystem Marketplace
    ]

    async def crawl(self, since: Optional[datetime] = None) -> List[RawKnowledgeItem]:
        """Fetch market intelligence from RSS feeds.

        Args:
            since: Only fetch articles after this date

        Returns:
            List of raw news/intelligence items
        """
        results = []

        for feed_url in self.RSS_FEEDS:
            try:
                feed_items = await self._fetch_feed(feed_url, since)
                results.extend(feed_items)
            except Exception as e:
                logger.error(f"[Market] Error fetching {feed_url}: {e}")

        logger.info(f"[Market] Fetched {len(results)} news items")
        return results

    async def _fetch_feed(self, feed_url: str, since: Optional[datetime]) -> List[RawKnowledgeItem]:
        """Fetch and parse RSS feed."""
        items = []

        try:
            response = await self.client.get(feed_url, timeout=15.0)
            if response.status_code != 200:
                logger.warning(f"Failed to fetch feed: {feed_url}")
                return items

            feed = feedparser.parse(response.content)

            for entry in feed.entries[:50]:  # Limit to 50 per feed
                # Filter by date
                published = None
                if hasattr(entry, 'published_parsed'):
                    published = datetime.fromtimestamp(entry.published_parsed)
                elif hasattr(entry, 'updated_parsed'):
                    published = datetime.fromtimestamp(entry.updated_parsed)

                if since and published and published < since:
                    continue

                # Get content
                content = getattr(entry, 'summary', getattr(entry, 'description', ''))
                if not content:
                    content = entry.get('content', '')

                items.append(RawKnowledgeItem(
                    title=entry.title,
                    content=content,
                    url=entry.link,
                    authors=[entry.author] if hasattr(entry, 'author') else [],
                    published_date=published,
                    metadata={
                        'feed_url': feed_url,
                        'tags': getattr(entry, 'tags', []),
                        'published': published.isoformat() if published else None
                    }
                ))

        except Exception as e:
            logger.error(f"Error parsing feed {feed_url}: {e}")

        return items

    async def parse(self, raw: RawKnowledgeItem) -> ParsedKnowledge:
        """Parse market news into knowledge."""
        summary = self._generate_news_summary(raw.content)

        # Classify by content
        subcategory = self._classify_market_news(raw.title, raw.content)

        return ParsedKnowledge(
            title=raw.title,
            content=raw.content,
            summary=summary,
            category='market',
            subcategory=subcategory,
            authors=raw.authors,
            source_reliability=0.75,  # Market news varies in reliability
            metadata={
                'source_url': raw.url,
                'published_date': raw.published_date.isoformat() if raw.published_date else None,
                'type': 'news'
            }
        )

    def _generate_news_summary(self, content: str) -> str:
        """Generate news summary."""
        words = content.split()
        if len(words) > 100:
            return ' '.join(words[:100]) + '...'
        return content

    def _classify_market_news(self, title: str, content: str) -> str:
        """Classify market news into subcategory."""
        text = (title + ' ' + content).lower()

        if 'price' in text or 'trading' in text:
            return 'price_news'
        elif 'policy' in text or 'regulation' in text:
            return 'regulatory_news'
        elif 'project' in text or 'credit' in text:
            return 'project_news'
        else:
            return 'general_news'
