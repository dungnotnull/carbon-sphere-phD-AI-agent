# backend/app/knowledge/ingestion/scheduler.py
"""APScheduler-based crawling schedule for Knowledge Brain."""
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from typing import Dict, Any
from datetime import datetime
from app.core.logging import logger
from app.core.config import settings

class KnowledgeCrawlScheduler:
    """Scheduler for automated Knowledge Brain crawling."""

    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.crawlers = {}
        self._init_from_config()

    def _init_from_config(self):
        """Initialize schedule from config."""
        crawl_config = settings.get("knowledge_brain", {}).get("crawl_schedules", {})

        # Default schedules if not in config
        default_schedules = {
            "arxiv": "0 3 * * 1",        # Weekly Monday 3am
            "registry": "0 2 * * *",      # Daily 2am
            "market": "0 6 * * *"         # Daily 6am
        }

        self.schedules = {**default_schedules, **crawl_config}

    def register_crawler(self, name: str, crawler, schedule: str):
        """Register a crawler with its schedule.

        Args:
            name: Crawler name
            crawler: Crawler instance
            schedule: Cron expression
        """
        self.crawlers[name] = crawler
        self.schedules[name] = schedule
        logger.info(f"Registered crawler: {name} with schedule {schedule}")

    async def setup_jobs(self):
        """Setup scheduled jobs for all crawlers."""
        for name, crawler in self.crawlers.items():
            schedule = self.schedules.get(name)

            if schedule:
                try:
                    self.scheduler.add_job(
                        self._crawl_wrapper(name, crawler),
                        CronTrigger.from_crontab(schedule),
                        id=f"crawl_{name}",
                        name=f"Crawl {name}"
                    )
                    logger.info(f"Scheduled job for {name}: {schedule}")
                except Exception as e:
                    logger.error(f"Failed to schedule {name}: {e}")

    async def _crawl_wrapper(self, name: str, crawler):
        """Wrapper for crawl job with error handling."""
        async def job():
            try:
                logger.info(f"[Scheduler] Starting scheduled crawl: {name}")
                items = await crawler.run()
                logger.info(f"[Scheduler] Completed crawl {name}: {len(items)} items")

                # Process items through Knowledge Brain
                # Would call knowledge processing pipeline here

            except Exception as e:
                logger.error(f"[Scheduler] Crawl job failed for {name}: {e}")

        return job

    def start(self):
        """Start the scheduler."""
        if not self.scheduler.running:
            self.scheduler.start()
            logger.info("Knowledge crawl scheduler started")

    def shutdown(self):
        """Shutdown the scheduler."""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("Knowledge crawl scheduler shutdown")

    async def trigger_crawl(self, name: str):
        """Manually trigger a crawl job.

        Args:
            name: Crawler name to trigger
        """
        if name in self.crawlers:
            crawler = self.crawlers[name]
            items = await crawler.run()
            logger.info(f"Manual crawl {name}: {len(items)} items")
            return items
        else:
            raise ValueError(f"Unknown crawler: {name}")

    def get_next_run_time(self, name: str) -> datetime:
        """Get next run time for a crawler.

        Args:
            name: Crawler name

        Returns:
            Next run datetime
        """
        job = self.scheduler.get_job(f"crawl_{name}")
        if job:
            return job.next_run_time
        return None

# Global scheduler instance
_scheduler = None

def get_crawl_scheduler() -> KnowledgeCrawlScheduler:
    """Get or create global scheduler instance."""
    global _scheduler
    if _scheduler is None:
        _scheduler = KnowledgeCrawlScheduler()
    return _scheduler
