# backend/app/collectors/gold_standard.py
import asyncio
import httpx
from typing import List, Dict, Any
from bs4 import BeautifulSoup
from app.collectors.base import BaseCollector, ProjectRaw, CreditRecord
from app.core.logging import logger
from datetime import datetime
import re

class GoldStandardCollector(BaseCollector):
    """Collector for Gold Standard registry data.

    Gold Standard focuses on sustainable development and carbon co-benefits.
    """

    def __init__(self):
        super().__init__()
        self.base_url = "https://registry.goldstandard.org"
        self.api_url = f"{self.base_url}/api"

    async def fetch_projects(self, limit: int = 100) -> List[ProjectRaw]:
        """Fetch project list from Gold Standard.

        Args:
            limit: Maximum number of projects to fetch

        Returns:
            List of raw project data
        """
        projects = []

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Gold Standard has a public API
                params = {
                    "limit": limit,
                    "offset": 0,
                    "status": "active"
                }

                response = await client.get(
                    f"{self.api_url}/projects",
                    params=params
                )

                if response.status_code == 200:
                    data = response.json()
                    for item in data.get("results", []):
                        project = ProjectRaw(
                            registry_id="gold_standard",
                            registry_project_id=str(item.get("id", "")),
                            name=item.get("name", ""),
                            developer=item.get("developer", ""),
                            country=item.get("country", ""),
                            region=item.get("region", ""),
                            project_type=item.get("project_type", ""),
                            methodology_id=item.get("methodology_id", ""),
                            methodology=item.get("methodology", ""),
                            vintage_start=item.get("vintage_start"),
                            vintage_end=item.get("vintage_end"),
                            credits_issued=item.get("total_issuances", 0),
                            credits_retired=item.get("total_retirements", 0),
                            status=item.get("status", "active"),
                            coordinates=item.get("location"),
                            metadata={
                                "url": f"{self.base_url}/projects/{item.get('id')}",
                                "sdg_impacts": item.get("sdg_impacts", []),
                                "certification_date": item.get("certification_date")
                            }
                        )
                        projects.append(project)

                    logger.info(f"Fetched {len(projects)} projects from Gold Standard")
                else:
                    logger.error(f"Gold Standard API error: {response.status_code}")

        except Exception as e:
            logger.error(f"Error fetching Gold Standard projects: {e}")

        return projects

    async def fetch_project_detail(self, project_id: str) -> Dict[str, Any]:
        """Fetch detailed project information.

        Args:
            project_id: Gold Standard project ID

        Returns:
            Detailed project data
        """
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                url = f"{self.api_url}/projects/{project_id}"
                response = await client.get(url)

                if response.status_code == 200:
                    data = response.json()
                    return {
                        "project_id": project_id,
                        "coordinates": data.get("location"),
                        "description": data.get("description", ""),
                        "proponent": data.get("project_proponent", ""),
                        "validation_date": data.get("validation_date", ""),
                        "sdg_impacts": data.get("sdg_impacts", []),
                        "documents": data.get("documents", [])
                    }

        except Exception as e:
            logger.error(f"Error fetching GS project detail {project_id}: {e}")

        return {}

    async def fetch_credits(self, project_id: str) -> List[CreditRecord]:
        """Fetch credit issuance and retirement records.

        Args:
            project_id: Gold Standard project ID

        Returns:
            List of credit records
        """
        credits = []

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                url = f"{self.api_url}/projects/{project_id}/transactions"
                response = await client.get(url)

                if response.status_code == 200:
                    data = response.json()
                    for record in data.get("transactions", []):
                        credits.append(CreditRecord(
                            registry="gold_standard",
                            project_id=project_id,
                            transaction_type=record.get("type", ""),
                            quantity=record.get("quantity", 0),
                            transaction_date=datetime.fromisoformat(record.get("date")),
                            vintage=record.get("vintage"),
                            buyer=record.get("buyer", ""),
                            metadata=record
                        ))

        except Exception as e:
            logger.error(f"Error fetching GS credits for {project_id}: {e}")

        return credits
