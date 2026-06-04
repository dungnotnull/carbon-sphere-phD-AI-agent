# backend/app/knowledge/ingestion/arxiv_crawler.py
"""arXiv research paper crawler for carbon/climate research."""
from typing import List, Optional
from datetime import datetime, timedelta
import httpx
import xml.etree.ElementTree as ET
from urllib.parse import urlencode
from app.knowledge.ingestion.base_crawler import (
    BaseKnowledgeCrawler,
    RawKnowledgeItem,
    ParsedKnowledge
)
from app.core.logging import logger

class ArxivCrawler(BaseKnowledgeCrawler):
    """Crawl arXiv for carbon/climate/MRV research papers."""

    source_name = "arxiv"
    source_type = "research"
    crawl_schedule = "0 3 * * 1"  # Weekly Monday 3am

    # Target categories
    CATEGORIES = [
        "cs.LG",        # Machine Learning
        "cs.AI",        # Artificial Intelligence
        "eess.SP",      # Signal Processing (satellite)
        "eess.IV",      # Image and Video Processing (remote sensing)
        "physics.ao-ph" # Atmospheric and Oceanic Physics
    ]

    # Search keywords
    KEYWORDS = [
        "carbon credit", "carbon offset", "carbon market",
        "MRV verification", "satellite monitoring deforestation",
        "REDD+", "carbon sequestration", "nature-based solutions",
        "greenwashing detection", "ESG scoring", "carbon pricing",
        "voluntary carbon market", "compliance carbon market",
        "remote sensing forest", "NDVI vegetation monitoring"
    ]

    async def crawl(self, since: Optional[datetime] = None) -> List[RawKnowledgeItem]:
        """Fetch research papers from arXiv.

        Args:
            since: Only fetch papers after this date

        Returns:
            List of raw research papers
        """
        since = since or (datetime.now() - timedelta(days=7))
        results = []

        try:
            # Build query for each keyword
            for keyword in self.KEYWORDS[:5]:  # Limit to 5 keywords per crawl
                query = f'all:"{keyword}"' + self._get_date_filter(since)

                params = {
                    'search_query': query,
                    'start': 0,
                    'max_results': 50,
                    'sortBy': 'submittedDate'
                }

                response = await self.client.get(
                    "http://export.arxiv.org/api/query",
                    params=params
                )

                if response.status_code == 200:
                    papers = self._parse_arxiv_response(response.text)
                    results.extend(papers)

            logger.info(f"[arXiv] Fetched {len(results)} papers")
            return results

        except Exception as e:
            logger.error(f"[arXiv] Crawl error: {e}")
            return []

    async def parse(self, raw: RawKnowledgeItem) -> ParsedKnowledge:
        """Parse arXiv paper into structured knowledge.

        Args:
            raw: Raw paper data

        Returns:
            Parsed knowledge
        """
        # Generate summary (would use LLM in production)
        summary = self._generate_summary(raw.content)

        # Determine category
        category, subcategory = self._classify_paper(raw.title, raw.content)

        return ParsedKnowledge(
            title=raw.title,
            content=raw.content,
            summary=summary,
            category=category,
            subcategory=subcategory,
            authors=raw.authors,
            doi=raw.doi,
            source_reliability=0.85,  # arXiv is generally reliable
            metadata={
                'source_url': raw.url,
                'published_date': raw.published_date.isoformat() if raw.published_date else None,
                'paper_type': 'preprint'
            }
        )

    def _get_date_filter(self, since: datetime) -> str:
        """Build arXiv date filter."""
        date_str = since.strftime("%Y%m%d")
        return f" AND submittedDate:[{date_str}* TO *]"

    def _parse_arxiv_response(self, xml_text: str) -> List[RawKnowledgeItem]:
        """Parse arXiv API XML response."""
        root = ET.fromstring(xml_text)
        papers = []

        for entry in root.findall('.//{http://www.w3.org/2005/Atom}entry'):
            title = entry.find('.//{http://www.w3.org/2005/Atom}title').text

            # Get abstract
            summary = entry.find('.//{http://www.w3.org/2005/Atom}summary')
            content = summary.text if summary is not None else ""

            # Get authors
            authors = []
            for author in entry.findall('.//{http://www.w3.org/2005/Atom}author'):
                name = author.find('.//{http://www.w3.org/2005/Atom}name')
                if name is not None:
                    authors.append(name.text)

            # Get links
            url = None
            for link in entry.findall('.//{http://www.w3.org/2005/Atom}link'):
                if link.get('rel') == 'alternate':
                    url = link.get('href')
                    break

            # Get published date
            published = entry.find('.//{http://www.w3.org/2005/Atom}published')
            published_date = None
            if published is not None:
                published_date = datetime.fromisoformat(published.text.replace('Z', '+00:00'))

            papers.append(RawKnowledgeItem(
                title=title,
                content=content,
                url=url,
                authors=authors,
                published_date=published_date
            ))

        return papers

    def _generate_summary(self, content: str) -> str:
        """Generate summary from abstract."""
        # Would use LLM (BART-large-CNN) in production
        # For now, truncate
        words = content.split()
        if len(words) > 100:
            return ' '.join(words[:100]) + '...'
        return content

    def _classify_paper(self, title: str, content: str) -> tuple:
        """Classify paper into category and subcategory."""
        title_lower = title.lower()
        content_lower = content.lower()

        # Simple keyword-based classification
        if 'satellite' in title_lower or 'remote sensing' in title_lower:
            return 'satellite', 'mrv'
        elif 'price' in title_lower or 'forecast' in title_lower:
            return 'market', 'forecasting'
        elif 'methodology' in title_lower or 'verification' in title_lower:
            return 'methodology', 'verification'
        else:
            return 'research', 'general'
