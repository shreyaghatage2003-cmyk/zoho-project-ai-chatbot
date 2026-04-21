from datetime import datetime, timedelta
import logging
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from backend.db.models import User
from backend.config import Settings

logger = logging.getLogger(__name__)


class ZohoClient:
    def __init__(self, user: User, db: AsyncSession, settings: Settings):
        self.user = user
        self.db = db
        self.settings = settings
        self._http = httpx.AsyncClient(timeout=30)
        self._portal_id: str | None = None
        self._portal_name: str | None = None

    async def _refresh_token_if_needed(self):
        if datetime.utcnow() >= self.user.token_expires_at - timedelta(seconds=60):
            resp = await self._http.post(
                f"{self.settings.zoho_accounts_url}/oauth/v2/token",
                params={
                    "refresh_token": self.user.refresh_token,
                    "client_id": self.settings.zoho_client_id,
                    "client_secret": self.settings.zoho_client_secret,
                    "grant_type": "refresh_token",
                },
            )
            resp.raise_for_status()
            data = resp.json()
            self.user.access_token = data["access_token"]
            self.user.token_expires_at = datetime.utcnow() + timedelta(seconds=data.get("expires_in", 3600))
            self.db.add(self.user)
            await self.db.commit()
            await self.db.refresh(self.user)

    async def _request(self, method: str, url: str, **kwargs) -> dict:
        """Make a request to an absolute URL."""
        await self._refresh_token_if_needed()
        headers = {"Authorization": f"Zoho-oauthtoken {self.user.access_token}"}
        resp = await self._http.request(method, url, headers=headers, **kwargs)
        logger.info("Zoho %s %s -> %s", method, url, resp.status_code)
        if not resp.content:
            logger.warning("Empty response from Zoho: %s %s", method, url)
            return {}
        try:
            return resp.json()
        except Exception:
            logger.error("Non-JSON response from Zoho: %s", resp.text[:200])
            resp.raise_for_status()
            return {}

    async def get_portal_id(self) -> tuple[str, str]:
        """Returns (portal_id, portal_name). Cached per instance."""
        if self._portal_id:
            return self._portal_id, self._portal_name

        # Zoho Projects portals endpoint
        url = f"{self.settings.zoho_api_base}/portals/"
        data = await self._request("GET", url)
        logger.info("Portals response keys: %s", list(data.keys()))

        portals = data.get("portals", [])
        if not portals:
            # Try alternate key
            portals = data.get("login_info", {}).get("portals", [])

        if not portals:
            raise ValueError(
                f"No Zoho Projects portal found. Response: {data}. "
                "Make sure your Zoho account has an active Projects portal."
            )

        portal = portals[0]
        self._portal_id = str(portal.get("id") or portal.get("zsoid") or "")
        self._portal_name = portal.get("name", "")
        logger.info("Using portal: %s (%s)", self._portal_name, self._portal_id)
        return self._portal_id, self._portal_name

    async def list_projects(self) -> list:
        portal_id, _ = await self.get_portal_id()
        url = f"{self.settings.zoho_api_base}/portal/{portal_id}/projects/"
        data = await self._request("GET", url)
        return data.get("projects", [])

    async def list_tasks(self, project_id: str, status: str = None, assignee: str = None, due_date: str = None) -> list:
        portal_id, _ = await self.get_portal_id()
        params = {}
        if status:
            params["status"] = status
        if assignee:
            params["owner"] = assignee
        if due_date:
            params["due_date"] = due_date
        url = f"{self.settings.zoho_api_base}/portal/{portal_id}/projects/{project_id}/tasks/"
        data = await self._request("GET", url, params=params)
        return data.get("tasks", [])

    async def get_task_details(self, project_id: str, task_id: str) -> dict:
        portal_id, _ = await self.get_portal_id()
        url = f"{self.settings.zoho_api_base}/portal/{portal_id}/projects/{project_id}/tasks/{task_id}/"
        data = await self._request("GET", url)
        tasks = data.get("tasks", [])
        return tasks[0] if tasks else {}

    async def create_task(self, project_id: str, name: str, assignee_id: str = None, due_date: str = None, priority: str = None) -> dict:
        portal_id, _ = await self.get_portal_id()
        payload: dict = {"name": name}
        if assignee_id:
            payload["person_responsible"] = assignee_id
        if due_date:
            payload["end_date"] = due_date
        if priority:
            payload["priority"] = priority
        url = f"{self.settings.zoho_api_base}/portal/{portal_id}/projects/{project_id}/tasks/"
        data = await self._request("POST", url, data=payload)
        tasks = data.get("tasks", [])
        return tasks[0] if tasks else data

    async def update_task(self, project_id: str, task_id: str, **fields) -> dict:
        portal_id, _ = await self.get_portal_id()
        url = f"{self.settings.zoho_api_base}/portal/{portal_id}/projects/{project_id}/tasks/{task_id}/"
        data = await self._request("POST", url, data=fields)
        tasks = data.get("tasks", [])
        return tasks[0] if tasks else data

    async def delete_task(self, project_id: str, task_id: str) -> dict:
        portal_id, _ = await self.get_portal_id()
        url = f"{self.settings.zoho_api_base}/portal/{portal_id}/projects/{project_id}/tasks/{task_id}/"
        return await self._request("DELETE", url)

    async def list_project_members(self, project_id: str) -> list:
        portal_id, _ = await self.get_portal_id()
        url = f"{self.settings.zoho_api_base}/portal/{portal_id}/projects/{project_id}/users/"
        data = await self._request("GET", url)
        return data.get("users", [])

    async def get_task_utilisation(self, project_id: str) -> dict:
        tasks = await self.list_tasks(project_id)
        members = await self.list_project_members(project_id)
        member_map = {m.get("id", m.get("zpuid", "")): m.get("name", "Unknown") for m in members}
        utilisation: dict = {}
        for task in tasks:
            owner = task.get("details", {}).get("owners", [{}])
            owner_id = owner[0].get("id", "") if owner else ""
            owner_name = member_map.get(owner_id, "Unassigned")
            if owner_name not in utilisation:
                utilisation[owner_name] = {"total": 0, "open": 0, "closed": 0}
            utilisation[owner_name]["total"] += 1
            status = task.get("status", {}).get("name", "").lower()
            if status in ("closed", "completed", "done"):
                utilisation[owner_name]["closed"] += 1
            else:
                utilisation[owner_name]["open"] += 1
        return utilisation

    async def aclose(self):
        await self._http.aclose()
