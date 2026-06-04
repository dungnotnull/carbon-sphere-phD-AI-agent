# backend/app/collectors/acr.py
import asyncio
import httpx
from typing import List
from bs4 import BeautifulSoup
from app.collectors.base import BaseCollector, ProjectRaw, CreditRecord
from app.core.logging import logger
from datetime import datetime

class ACRCollector(BaseCollector):
    """Collector for American Carbon Registry (ACR).

    ACR is a US-based carbon registry focusing on North American projects.
    """

    def __init__(self):
        super().__init__()
        self.base_url = "https://acr2.apx.com"

    async def fetch_projects(self, limit: int = 100) -> List[ProjectRaw]:
        """Fetch project list from ACR.

        Args:
            limit: Maximum number of projects to fetch

        Returns:
            List of raw project data
        """
        projects = []

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # ACR uses APX platform
                url = f"{self.base_url}/my/api/series"
                params = {
                    "skip": 0,
                    "take": limit,
                    "scope": "all"
                }

                response = await client.get(url, params=params)

                if response.status_code == 200:
                    data = response.json()
                    for item in data.get("series", []):
                        project = ProjectRaw(
                            registry_id="acr",
                            registry_project_id=str(item.get("id", "")),
                            name=item.get("name", ""),
                            developer=item.get("projectDeveloper", ""),
                            country=item.get("country", "United States"),
                            region=item.get("region", ""),
                            project_type=item.get("projectType", ""),
                            methodology_id=item.get("methodologyId", ""),
                            methodology=item.get("methodology", ""),
                            vintage_start=item.get("vintageStart"),
                            vintage_end=item.get("vintageEnd"),
                            credits_issued=item.get("issued", 0),
                            credits_retired=item.get("retired", 0),
                            status=item.get("status", "active"),
                            coordinates=item.get("location"),
                            metadata={
                                "url": f"{self.base_url}/my/project/{item.get('id')}",
                                "protocol": item.get("protocol", ""),
                                "apex_id": item.get("apexId")
                            }
                        )
                        projects.append(project)

                    logger.info(f"Fetched {len(projects)} projects from ACR")
                else:
                    logger.error(f"ACR API error: {response.status_code}")

        except Exception as e:
            logger.error(f"Error fetching ACR projects: {e}")

        return projects

    async def fetch_credits(self, project_id: str) -> List[CreditRecord]:
        """Fetch credit records from ACR.

        Args:
            project_id: ACR project ID

        Returns:
            List of credit records
        """
        credits = []

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                url = f"{self.base_url}/my/api/series/{project_id}/transactions"
                response = await client.get(url)

                if response.status_code == 200:
                    data = response.json()
                    for record in data.get("transactions", []):
                        credits.append(CreditRecord(
                            registry="acr",
                            project_id=project_id,
                            transaction_type=record.get("transactionType", ""),
                            quantity=record.get("quantity", 0),
                            transaction_date=datetime.fromisoformat(record.get("transactionDate")),
                            vintage=record.get("vintage"),
                            buyer=record.get("buyer", ""),
                            metadata=record
                        ))

        except Exception as e:
            logger.error(f"Error fetching ACR credits for {project_id}: {e}")

        return credits
