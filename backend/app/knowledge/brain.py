# backend/app/knowledge/brain.py
"""Knowledge Brain orchestrator - continuous learning system."""
from typing import Dict, List, Optional
from datetime import datetime
from app.core.logging import logger
from app.core.config import settings

class KnowledgeBrain:
    """Main orchestrator for the Knowledge Brain system.

    Coordinates:
    - Ingestion from external sources (arXiv, registries, market)
    - Processing (chunking, embedding, deduplication)
    - Learning (bandit ranking, feedback, pruning)
    - Retrieval (semantic search with reranking)
    """

    def __init__(self):
        self.config = settings.get("knowledge_brain", {})
        self.is_running = False

    async def start(self):
        """Start the Knowledge Brain system."""
        if self.is_running:
            logger.warning("Knowledge Brain already running")
            return

        logger.info("Starting Knowledge Brain system")

        # Start ingestion scheduler
        await self._start_ingestion()

        # Start learning loop
        await self._start_learning()

        self.is_running = True
        logger.info("Knowledge Brain started successfully")

    async def stop(self):
        """Stop the Knowledge Brain system."""
        if not self.is_running:
            return

        logger.info("Stopping Knowledge Brain")
        self.is_running = False

    async def _start_ingestion(self):
        """Start the ingestion scheduler."""
        from app.knowledge.ingestion.scheduler import get_crawl_scheduler

        scheduler = get_crawl_scheduler()
        await scheduler.start()

        logger.info("Ingestion scheduler started")

    async def _start_learning(self):
        """Start the continuous learning loop."""
        from app.knowledge.learning.bandit_ranker import get_pruner

        pruner = get_pruner()

        # Run pruning periodically
        # In production, this would be a background task
        logger.info("Learning loop initialized")

    async def ingest_source(
        self,
        source_type: str,
        source_config: Optional[Dict] = None
    ) -> Dict:
        """Manually trigger ingestion from a specific source.

        Args:
            source_type: Type of source (arxiv, registry, market)
            source_config: Optional source-specific configuration

        Returns:
            Ingestion statistics
        """
        logger.info(f"Manual ingestion triggered: {source_type}")

        if source_type == "arxiv":
            return await self._ingest_arxiv(source_config or {})
        elif source_type == "registry":
            return await self._ingest_registry(source_config or {})
        elif source_type == "market":
            return await self._ingest_market(source_config or {})
        else:
            raise ValueError(f"Unknown source type: {source_type}")

    async def _ingest_arxiv(self, config: Dict) -> Dict:
        """Ingest from arXiv."""
        from app.knowledge.ingestion.arxiv_crawler import ArXivCrawler

        crawler = ArXivCrawler()
        query = config.get("query", "carbon credit OR climate finance")

        items = await crawler.search(query, max_results=config.get("max_results", 50))

        # Process and store
        stored = await self._process_and_store(items)

        return {
            "source": "arxiv",
            "queried": len(items),
            "stored": stored,
            "timestamp": datetime.now().isoformat()
        }

    async def _ingest_registry(self, config: Dict) -> Dict:
        """Ingest from registry methodologies."""
        from app.knowledge.ingestion.registry_crawler import RegistryCrawler

        crawler = RegistryCrawler()
        registry = config.get("registry", "verra")

        items = await crawler.crawl_methodologies(registry)

        stored = await self._process_and_store(items)

        return {
            "source": f"registry:{registry}",
            "queried": len(items),
            "stored": stored,
            "timestamp": datetime.now().isoformat()
        }

    async def _ingest_market(self, config: Dict) -> Dict:
        """Ingest from market intelligence."""
        from app.knowledge.ingestion.market_crawler import MarketCrawler

        crawler = MarketCrawler()
        source = config.get("source", "carbon_pulse")

        items = await crawler.crawl(source)

        stored = await self._process_and_store(items)

        return {
            "source": f"market:{source}",
            "queried": len(items),
            "stored": stored,
            "timestamp": datetime.now().isoformat()
        }

    async def _process_and_store(self, items: List) -> int:
        """Process and store knowledge items."""
        from app.knowledge.processing.chunker import KnowledgeChunker
        from app.knowledge.processing.chunker import KnowledgeClassifier
        from app.knowledge.learning.deduplicator import get_deduplicator
        from app.knowledge.learning.deduplicator import get_knowledge_embedder

        chunker = KnowledgeChunker()
        classifier = KnowledgeClassifier()
        deduplicator = get_deduplicator()
        embedder = get_knowledge_embedder()

        stored_count = 0

        for item in items:
            try:
                # Extract content
                content = item.content

                # Classify
                category, subcategory = classifier.classify(
                    item.title,
                    content
                )

                # Chunk
                chunks = chunker.chunk_text(content)

                # Check for duplicates
                existing_embeddings = []  # Would fetch from DB
                is_duplicate = await deduplicator.is_duplicate(
                    content,
                    existing_embeddings
                )

                if is_duplicate:
                    logger.info(f"Duplicate skipped: {item.title}")
                    continue

                # Embed chunks
                embeddings = await embedder.embed(chunks)

                # Store to database
                await self._store_to_database({
                    "title": item.title,
                    "content": content,
                    "category": category,
                    "subcategory": subcategory,
                    "chunks": chunks,
                    "embeddings": embeddings,
                    "provenance": item.provenance
                })

                stored_count += 1

            except Exception as e:
                logger.error(f"Failed to process item: {e}")

        return stored_count

    async def _store_to_database(self, data: Dict):
        """Store processed knowledge to database."""
        # Would insert into knowledge_entries table
        logger.debug(f"Storing knowledge: {data['title']}")

    async def search(
        self,
        query: str,
        top_k: int = 10,
        min_quality_score: float = 0.3
    ) -> List[Dict]:
        """Search knowledge base.

        Args:
            query: Search query
            top_k: Number of results
            min_quality_score: Minimum quality threshold

        Returns:
            Ranked knowledge entries
        """
        from app.knowledge.retrieval.searcher import get_knowledge_searcher

        searcher = get_knowledge_searcher()
        return await searcher.search(query, top_k, min_quality_score)

    async def submit_feedback(
        self,
        entry_id: str,
        feedback_type: str,
        feedback_value: float,
        context: Optional[Dict] = None
    ) -> Dict:
        """Submit feedback signal for learning.

        Args:
            entry_id: Knowledge entry ID
            feedback_type: Type of feedback (user_feedback, prediction_accuracy, etc.)
            feedback_value: Feedback value (-1 to 1)
            context: Additional context

        Returns:
            Updated quality metrics
        """
        from app.knowledge.learning.bandit_ranker import get_feedback_engine

        feedback_engine = get_feedback_engine()
        return await feedback_engine.process_feedback(
            entry_id,
            feedback_type,
            feedback_value,
            context
        )

    async def get_stats(self) -> Dict:
        """Get Knowledge Brain statistics.

        Returns:
            System statistics
        """
        from app.knowledge.llm_gateway.gateway import get_llm_gateway

        llm_gateway = get_llm_gateway()
        llm_stats = await llm_gateway.get_usage_stats()

        return {
            "is_running": self.is_running,
            "llm_usage": llm_stats,
            "total_entries": 0,  # Would query database
            "categories": {
                "methodology": 0,
                "market": 0,
                "regulatory": 0,
                "technical": 0,
                "satellite": 0
            },
            "learning_config": {
                "algorithm": self.config.get("ranking_algorithm", "ucb1"),
                "dedup_threshold": self.config.get("dedup_similarity_threshold", 0.92)
            }
        }

# Global instance
_brain = None

def get_knowledge_brain() -> KnowledgeBrain:
    """Get or create global Knowledge Brain instance."""
    global _brain
    if _brain is None:
        _brain = KnowledgeBrain()
    return _brain
