# backend/app/collectors/verra.py
import asyncio
import httpx
from typing import List, Dict, Any
from bs4 import BeautifulSoup
from app.collectors.base import BaseCollector, ProjectRaw, CreditRecord
from app.core.logging import logger
from datetime import datetime
import re

class VerraCollector(BaseCollector):
    """Collector for Verra (VCS) registry data.

    Verra is the largest voluntary carbon market registry.
    """

    def __init__(self):
        super().__init__()
        self.base_url = "https://registry.verra.org"
        self.project_search_url = f"{self.base_url}/app/ui/project/SearchProjectDetail"

    async def fetch_projects(self, limit: int = 100) -> List[ProjectRaw]:
        """Fetch project list from Verra.

        Args:
            limit: Maximum number of projects to fetch

        Returns:
            List of raw project data
        """
        projects = []

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Verra project search (public listing)
                # Note: In production, you'd use their official API or authenticated access
                params = {
                    "rows": limit,
                    "start": 0,
                    "sortColumn": "project_id",
                    "sortOrder": "asc"
                }

                response = await client.get(
                    f"{self.base_url}/app/ui/SearchProjects",
                    params=params,
                    headers={"Accept": "application/json"}
                )

                if response.status_code == 200:
                    data = response.json()
                    # Parse projects from response
                    # Structure depends on actual Verra API response
                    for item in data.get("projects", [])[:limit]:
                        project = ProjectRaw(
                            registry_id="verra",
                            registry_project_id=item.get("project_id", ""),
                            name=item.get("project_name", ""),
                            developer=item.get("project_developer", ""),
                            country=item.get("country", ""),
                            region=item.get("region", ""),
                            project_type=item.get("project_type", ""),
                            methodology_id=item.get("methodology_id", ""),
                            methodology=item.get("methodology", ""),
                            vintage_start=item.get("vintage_start"),
                            vintage_end=item.get("vintage_end"),
                            credits_issued=item.get("credits_issued", 0),
                            credits_retired=item.get("credits_retired", 0),
                            status=item.get("status", "active"),
                            coordinates=None,  # Would need detail lookup
                            metadata={
                                "url": f"{self.base_url}/app/ui/detail/project/{item.get('project_id')}",
                                "program": "VCS",
                                "scope": item.get("scope", ""),
                                "reviewed_at": item.get("review_date")
                            }
                        )
                        projects.append(project)

                    logger.info(f"Fetched {len(projects)} projects from Verra")
                else:
                    logger.error(f"Verra API error: {response.status_code}")

        except Exception as e:
            logger.error(f"Error fetching Verra projects: {e}")

        return projects

    async def fetch_project_detail(self, project_id: str) -> Dict[str, Any]:
        """Fetch detailed project information.

        Args:
            project_id: Verra project ID

        Returns:
            Detailed project data including coordinates
        """
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                url = f"{self.base_url}/app/ui/detail/project/{project_id}"
                response = await client.get(url)

                if response.status_code == 200:
                    soup = BeautifulSoup(response.text, 'html.parser')

                    # Extract coordinates if available
                    coordinates = None
                    lat_elem = soup.find("span", {"id": "latitude"})
                    lon_elem = soup.find("span", {"id": "longitude"})

                    if lat_elem and lon_elem:
                        try:
                            lat = float(lat_elem.text.strip())
                            lon = float(lon_elem.text.strip())
                            coordinates = {
                                "type": "Point",
                                "coordinates": [lon, lat]
                            }
                        except ValueError:
                            pass

                    return {
                        "project_id": project_id,
                        "coordinates": coordinates,
                        "description": soup.find("div", {"class": "project-description"}).text.strip() if soup.find("div", {"class": "project-description"}) else "",
                        "proponent": soup.find("span", {"id": "proponent"}).text.strip() if soup.find("span", {"id": "proponent"}) else "",
                        "validation_date": soup.find("span", {"id": "validation_date"}).text.strip() if soup.find("span", {"id": "validation_date"}) else ""
                    }

        except Exception as e:
            logger.error(f"Error fetching Verra project detail {project_id}: {e}")

        return {}

    async def fetch_credits(self, project_id: str) -> List[CreditRecord]:
        """Fetch credit issuance and retirement records.

        Args:
            project_id: Verra project ID

        Returns:
            List of credit records
        """
        credits = []

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                url = f"{self.base_url}/app/ui/detail/project/{project_id}/credits"
                response = await client.get(url)

                if response.status_code == 200:
                    data = response.json()
                    for record in data.get("credits", []):
                        credits.append(CreditRecord(
                            registry="verra",
                            project_id=project_id,
                            transaction_type=record.get("type", ""),
                            quantity=record.get("quantity", 0),
                            transaction_date=datetime.fromisoformat(record.get("date")),
                            vintage=record.get("vintage"),
                            buyer=record.get("buyer", ""),
                            metadata=record
                        ))

        except Exception as e:
            logger.error(f"Error fetching Verra credits for {project_id}: {e}")

        return credits
