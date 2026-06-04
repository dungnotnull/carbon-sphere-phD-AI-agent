# backend/app/collectors/car.py
import asyncio
import httpx
from typing import List
from bs4 import BeautifulSoup
from app.collectors.base import BaseCollector, ProjectRaw, CreditRecord
from app.core.logging import logger
from datetime import datetime

class CARCollector(BaseCollector):
    """Collector for Climate Action Reserve (CAR).

    CAR is a US-based registry focused on North American climate projects.
    """

    def __init__(self):
        super().__init__()
        self.base_url = "https://americancarbonregistry.org"
        self.api_url = "https://api.climatereserve.org"

    async def fetch_projects(self, limit: int = 100) -> List[ProjectRaw]:
        """Fetch project list from CAR.

        Args:
            limit: Maximum number of projects to fetch

        Returns:
            List of raw project data
        """
        projects = []

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                url = f"{self.api_url}/projects"
                params = {
                    "per_page": limit,
                    "page": 1
                }

                response = await client.get(url, params=params)

                if response.status_code == 200:
                    data = response.json()
                    for item in data.get("data", []):
                        project = ProjectRaw(
                            registry_id="car",
                            registry_project_id=str(item.get("id", "")),
                            name=item.get("project_name", ""),
                            developer=item.get("project_developer", ""),
                            country=item.get("country", "United States"),
                            region=item.get("state", ""),
                            project_type=item.get("project_type", ""),
                            methodology_id=item.get("protocol_id", ""),
                            methodology=item.get("protocol", ""),
                            vintage_start=item.get("vintage_start"),
                            vintage_end=item.get("vintage_end"),
                            credits_issued=item.get("issuances", 0),
                            credits_retired=item.get("retirements", 0),
                            status=item.get("status", "active"),
                            coordinates=item.get("location"),
                            metadata={
                                "url": f"{self.base_url}/project-details/{item.get('id')}",
                                "protocol": item.get("protocol", ""),
                                "first_credit_date": item.get("first_issuance_date")
                            }
                        )
                        projects.append(project)

                    logger.info(f"Fetched {len(projects)} projects from CAR")
                else:
                    logger.error(f"CAR API error: {response.status_code}")

        except Exception as e:
            logger.error(f"Error fetching CAR projects: {e}")

        return projects

    async def fetch_credits(self, project_id: str) -> List[CreditRecord]:
        """Fetch credit records from CAR.

        Args:
            project_id: CAR project ID

        Returns:
            List of credit records
        """
        credits = []

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                url = f"{self.api_url}/projects/{project_id}/issuances"
                response = await client.get(url)

                if response.status_code == 200:
                    data = response.json()
                    for record in data.get("data", []):
                        credits.append(CreditRecord(
                            registry="car",
                            project_id=project_id,
                            transaction_type="issuance",
                            quantity=record.get("quantity", 0),
                            transaction_date=datetime.fromisoformat(record.get("issuance_date")),
                            vintage=record.get("vintage_year"),
                            buyer="",
                            metadata=record
                        ))

                # Fetch retirements
                url = f"{self.api_url}/projects/{project_id}/retirements"
                response = await client.get(url)

                if response.status_code == 200:
                    data = response.json()
                    for record in data.get("data", []):
                        credits.append(CreditRecord(
                            registry="car",
                            project_id=project_id,
                            transaction_type="retirement",
                            quantity=record.get("quantity", 0),
                            transaction_date=datetime.fromisoformat(record.get("retirement_date")),
                            vintage=record.get("vintage_year"),
                            buyer=record.get("retirement_buyer", ""),
                            metadata=record
                        ))

        except Exception as e:
            logger.error(f"Error fetching CAR credits for {project_id}: {e}")

        return credits
