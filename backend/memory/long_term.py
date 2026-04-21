import json
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from backend.db.models import ConversationMemory


class LongTermMemory:
    """Persistent memory stored in DB per user."""

    def __init__(self, user_id: int, db: AsyncSession):
        self.user_id = user_id
        self.db = db

    async def get(self, key: str):
        result = await self.db.execute(
            select(ConversationMemory).where(
                ConversationMemory.user_id == self.user_id,
                ConversationMemory.key == key,
            )
        )
        row = result.scalar_one_or_none()
        if row is None:
            return None
        try:
            return json.loads(row.value)
        except (json.JSONDecodeError, TypeError):
            return row.value

    async def set(self, key: str, value):
        result = await self.db.execute(
            select(ConversationMemory).where(
                ConversationMemory.user_id == self.user_id,
                ConversationMemory.key == key,
            )
        )
        row = result.scalar_one_or_none()
        serialized = json.dumps(value) if not isinstance(value, str) else value
        if row:
            row.value = serialized
            row.updated_at = datetime.utcnow()
        else:
            row = ConversationMemory(
                user_id=self.user_id,
                key=key,
                value=serialized,
                updated_at=datetime.utcnow(),
            )
            self.db.add(row)
        await self.db.commit()

    async def get_all(self) -> dict:
        result = await self.db.execute(
            select(ConversationMemory).where(ConversationMemory.user_id == self.user_id)
        )
        rows = result.scalars().all()
        out = {}
        for row in rows:
            try:
                out[row.key] = json.loads(row.value)
            except (json.JSONDecodeError, TypeError):
                out[row.key] = row.value
        return out

    async def save_projects(self, projects: list):
        """Store all projects as a lookup map: name -> id."""
        project_map = {}
        for p in projects:
            pid = str(p.get("id_string") or p.get("id"))
            name = p.get("name", "")
            project_map[name.lower()] = {"id": pid, "name": name, "status": p.get("status", "")}
        await self.set("projects_map", project_map)
        # Also store ordered list for "first one", "second one" references
        ordered = [{"id": str(p.get("id_string") or p.get("id")), "name": p.get("name", "")} for p in projects]
        await self.set("projects_ordered", ordered)

    async def save_tasks(self, project_id: str, project_name: str, tasks: list):
        """Store tasks for a project: task_name -> task_id."""
        task_map = {}
        for t in tasks:
            tid = str(t.get("id_string") or t.get("id"))
            name = t.get("name", "")
            owners = t.get("details", {}).get("owners", [])
            owner = owners[0].get("name", "Unassigned") if owners else "Unassigned"
            task_map[name.lower()] = {
                "id": tid,
                "name": name,
                "status": t.get("status", {}).get("name", "N/A"),
                "owner": owner,
                "due": t.get("end_date", "N/A"),
            }
        await self.set(f"tasks_map_{project_id}", task_map)

    async def find_project(self, query: str) -> dict | None:
        """Find a project by name (fuzzy) or ordinal (first, second...)."""
        query = query.lower().strip()

        # Ordinal references
        ordinals = {"first": 0, "1st": 0, "second": 1, "2nd": 1, "third": 2, "3rd": 2}
        ordered = await self.get("projects_ordered") or []
        for word, idx in ordinals.items():
            if word in query and idx < len(ordered):
                return ordered[idx]

        # Name match
        project_map = await self.get("projects_map") or {}
        # Exact match
        if query in project_map:
            return project_map[query]
        # Partial match
        for key, val in project_map.items():
            if query in key or key in query:
                return val
        return None

    async def find_task(self, project_id: str, query: str) -> dict | None:
        """Find a task by name (fuzzy) in a project."""
        query = query.lower().strip()
        task_map = await self.get(f"tasks_map_{project_id}") or {}
        if query in task_map:
            return task_map[query]
        for key, val in task_map.items():
            if query in key or key in query:
                return val
        return None

    async def get_all_tasks(self, project_id: str) -> dict:
        return await self.get(f"tasks_map_{project_id}") or {}
