from langchain_core.tools import tool
from typing import Optional
from backend.zoho.client import ZohoClient


def build_query_tools(zoho: ZohoClient):
    @tool
    async def list_projects() -> str:
        """List all Zoho projects for the authenticated user."""
        projects = await zoho.list_projects()
        if not projects:
            return "No projects found."
        lines = [f"- [{p.get('id')}] {p.get('name', 'Unnamed')} (Status: {p.get('status', 'N/A')})" for p in projects]
        return "Your projects:\n" + "\n".join(lines)

    @tool
    async def list_tasks(project_id: str, status: Optional[str] = None, assignee: Optional[str] = None, due_date: Optional[str] = None) -> str:
        """List tasks for a project. Optionally filter by status, assignee, or due_date."""
        tasks = await zoho.list_tasks(project_id, status=status, assignee=assignee, due_date=due_date)
        if not tasks:
            return f"No tasks found for project {project_id}."
        lines = []
        for t in tasks:
            owner = t.get("details", {}).get("owners", [{}])
            owner_name = owner[0].get("name", "Unassigned") if owner else "Unassigned"
            lines.append(f"- [{t.get('id')}] {t.get('name')} | Status: {t.get('status', {}).get('name', 'N/A')} | Assignee: {owner_name} | Due: {t.get('end_date', 'N/A')}")
        return f"Tasks for project {project_id}:\n" + "\n".join(lines)

    @tool
    async def get_task_details(project_id: str, task_id: str) -> str:
        """Get full details of a single task by project_id and task_id."""
        task = await zoho.get_task_details(project_id, task_id)
        if not task:
            return f"Task {task_id} not found."
        owner = task.get("details", {}).get("owners", [{}])
        owner_name = owner[0].get("name", "Unassigned") if owner else "Unassigned"
        return (
            f"Task: {task.get('name')}\n"
            f"ID: {task.get('id')}\n"
            f"Status: {task.get('status', {}).get('name', 'N/A')}\n"
            f"Priority: {task.get('priority', 'N/A')}\n"
            f"Assignee: {owner_name}\n"
            f"Due Date: {task.get('end_date', 'N/A')}\n"
            f"Description: {task.get('description', 'N/A')}"
        )

    @tool
    async def list_project_members(project_id: str) -> str:
        """Get all members of a project with their roles."""
        members = await zoho.list_project_members(project_id)
        if not members:
            return f"No members found for project {project_id}."
        lines = [f"- [{m.get('id', m.get('zpuid', 'N/A'))}] {m.get('name', 'Unknown')} | Role: {m.get('role', 'N/A')} | Email: {m.get('email', 'N/A')}" for m in members]
        return f"Members of project {project_id}:\n" + "\n".join(lines)

    @tool
    async def get_task_utilisation(project_id: str) -> str:
        """Summarise task load per member across a project."""
        util = await zoho.get_task_utilisation(project_id)
        if not util:
            return f"No task utilisation data for project {project_id}."
        lines = [f"- {name}: {data['total']} total ({data['open']} open, {data['closed']} closed)" for name, data in util.items()]
        return f"Task utilisation for project {project_id}:\n" + "\n".join(lines)

    return [list_projects, list_tasks, get_task_details, list_project_members, get_task_utilisation]


def build_action_tools(zoho: ZohoClient):
    @tool
    async def create_task(project_id: str, name: str, assignee_id: Optional[str] = None, due_date: Optional[str] = None, priority: Optional[str] = None) -> str:
        """Create a new task in a given project."""
        task = await zoho.create_task(project_id, name, assignee_id=assignee_id, due_date=due_date, priority=priority)
        return f"Task created: [{task.get('id')}] {task.get('name')}"

    @tool
    async def update_task(project_id: str, task_id: str, status: Optional[str] = None, assignee_id: Optional[str] = None, due_date: Optional[str] = None, priority: Optional[str] = None) -> str:
        """Update task status, assignee, due date, or priority."""
        fields = {}
        if status:
            fields["status"] = status
        if assignee_id:
            fields["person_responsible"] = assignee_id
        if due_date:
            fields["end_date"] = due_date
        if priority:
            fields["priority"] = priority
        task = await zoho.update_task(project_id, task_id, **fields)
        return f"Task updated: [{task.get('id')}] {task.get('name')}"

    @tool
    async def delete_task(project_id: str, task_id: str) -> str:
        """Delete a task by project_id and task_id. task_id must be the numeric ID, not the display key."""
        import logging
        logging.getLogger("zoho.tools").info("DELETE task_id=%s project_id=%s", task_id, project_id)
        result = await zoho.delete_task(project_id, task_id)
        logging.getLogger("zoho.tools").info("DELETE result: %s", result)
        # Check for error in response
        if isinstance(result, dict) and result.get("error"):
            err = result["error"]
            return f"Delete failed: {err.get('message', str(err))}"
        return f"Task {task_id} has been deleted (moved to Trash) from project {project_id}."

    return [create_task, update_task, delete_task]
