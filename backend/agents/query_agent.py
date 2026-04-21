import logging
from backend.zoho.client import ZohoClient
from backend.memory.long_term import LongTermMemory

logger = logging.getLogger(__name__)


class QueryAgent:
    def __init__(self, zoho: ZohoClient, long_term: LongTermMemory = None):
        self.zoho = zoho
        self.long_term = long_term

    async def run(self, message: str, session_context: dict) -> str:
        msg = message.lower()
        try:
            # ── PROJECTS ──────────────────────────────────────────────────
            if any(w in msg for w in ["project", "projects", "what project", "list project", "show project", "my project"]):
                projects = await self.zoho.list_projects()
                if not projects:
                    return "You have no projects in your Zoho account."

                # Save all to long-term memory
                if self.long_term:
                    await self.long_term.save_projects(projects)

                # Set first project as current context
                first = projects[0]
                session_context["current_project_id"] = str(first.get("id_string") or first.get("id"))
                session_context["current_project_name"] = first.get("name", "")

                lines = ["**Your Projects:**\n"]
                for i, p in enumerate(projects):
                    lines.append(f"{i+1}. **{p.get('name')}** — Status: {p.get('status', 'N/A')}")
                lines.append("\n_Tip: Say 'show tasks for [project name]' or 'show tasks for the first one'_")
                return "\n".join(lines)

            # ── TASKS ──────────────────────────────────────────────────────
            elif any(w in msg for w in ["task", "tasks", "show task", "list task"]):
                # Try to resolve project from message
                project_id = None
                project_name = None

                # Check if user mentioned a project name or ordinal
                if self.long_term:
                    # Extract project reference from message
                    # Remove common words to get the project name hint
                    hint = msg
                    for w in ["show", "list", "tasks", "task", "for", "the", "in", "of", "project", "me"]:
                        hint = hint.replace(w, " ")
                    hint = hint.strip()

                    if hint:
                        found = await self.long_term.find_project(hint)
                        if found:
                            project_id = found["id"]
                            project_name = found["name"]

                # Fall back to session context
                if not project_id:
                    project_id = session_context.get("current_project_id")
                    project_name = session_context.get("current_project_name", "the project")

                if not project_id:
                    return "Which project? Say **'What projects do I have?'** first, then ask for tasks by project name."

                # Update session context
                session_context["current_project_id"] = project_id
                session_context["current_project_name"] = project_name

                tasks = await self.zoho.list_tasks(project_id)
                if not tasks:
                    return f"No tasks found in project **{project_name}**."

                # Save tasks to long-term memory
                if self.long_term:
                    await self.long_term.save_tasks(project_id, project_name, tasks)

                lines = [f"**Tasks in {project_name}:**\n"]
                for t in tasks:
                    owners = t.get("details", {}).get("owners", [])
                    owner = owners[0].get("name", "Unassigned") if owners else "Unassigned"
                    tid = str(t.get("id_string") or t.get("id"))
                    status = t.get("status", {}).get("name", "N/A")
                    due = t.get("end_date", "N/A")
                    lines.append(f"- **{t.get('name')}** | ID: `{tid}` | Status: {status} | Assignee: {owner} | Due: {due}")
                lines.append("\n_To delete or update a task, say 'delete task [name]' or 'update task [name]'_")
                return "\n".join(lines)

            # ── MEMBERS ────────────────────────────────────────────────────
            elif any(w in msg for w in ["member", "members", "team", "who is", "people", "user", "users"]):
                project_id = session_context.get("current_project_id")
                project_name = session_context.get("current_project_name", "the project")
                if not project_id and self.long_term:
                    ordered = await self.long_term.get("projects_ordered") or []
                    if ordered:
                        project_id = ordered[0]["id"]
                        project_name = ordered[0]["name"]
                if not project_id:
                    return "Please first ask **'What projects do I have?'**"
                members = await self.zoho.list_project_members(project_id)
                if not members:
                    return f"No members found in **{project_name}**."
                lines = [f"**Members of {project_name}:**\n"]
                for m in members:
                    lines.append(f"- **{m.get('name', 'Unknown')}** | Role: {m.get('role', 'N/A')} | Email: {m.get('email', 'N/A')}")
                return "\n".join(lines)

            # ── UTILISATION ────────────────────────────────────────────────
            elif any(w in msg for w in ["utilisation", "utilization", "workload", "load", "most task", "who has", "task load"]):
                project_id = session_context.get("current_project_id")
                project_name = session_context.get("current_project_name", "the project")
                if not project_id and self.long_term:
                    ordered = await self.long_term.get("projects_ordered") or []
                    if ordered:
                        project_id = ordered[0]["id"]
                        project_name = ordered[0]["name"]
                if not project_id:
                    return "Please first ask **'What projects do I have?'**"
                util = await self.zoho.get_task_utilisation(project_id)
                if not util:
                    return f"No task data in **{project_name}**."
                sorted_util = sorted(util.items(), key=lambda x: x[1]["total"], reverse=True)
                lines = [f"**Task Utilisation in {project_name}:**\n"]
                for name, d in sorted_util:
                    lines.append(f"- **{name}**: {d['total']} total ({d['open']} open, {d['closed']} closed)")
                return "\n".join(lines)

            # ── TASK DETAILS ───────────────────────────────────────────────
            elif "detail" in msg or "get task" in msg:
                project_id = session_context.get("current_project_id")
                task_id = session_context.get("current_task_id")
                if not project_id or not task_id:
                    return "Please use **'show tasks'** first to see task IDs, then ask for details."
                task = await self.zoho.get_task_details(project_id, task_id)
                if not task:
                    return "Task not found."
                owners = task.get("details", {}).get("owners", [])
                owner = owners[0].get("name", "Unassigned") if owners else "Unassigned"
                return (
                    f"**{task.get('name')}**\n"
                    f"- Status: {task.get('status', {}).get('name', 'N/A')}\n"
                    f"- Priority: {task.get('priority', 'N/A')}\n"
                    f"- Assignee: {owner}\n"
                    f"- Due: {task.get('end_date', 'N/A')}\n"
                    f"- Description: {task.get('description', 'N/A')}"
                )

            # ── FALLBACK ───────────────────────────────────────────────────
            else:
                # Try to restore from long-term memory
                if self.long_term:
                    ordered = await self.long_term.get("projects_ordered") or []
                    if ordered and not session_context.get("current_project_id"):
                        session_context["current_project_id"] = ordered[0]["id"]
                        session_context["current_project_name"] = ordered[0]["name"]
                        return (
                            f"I remember you were working on **{ordered[0]['name']}**.\n\n"
                            "You can ask me to:\n"
                            "- **Show tasks** for a project\n"
                            "- **List members** of a project\n"
                            "- **Check workload** / task utilisation\n"
                            "- **Create**, **update**, or **delete** tasks"
                        )

                projects = await self.zoho.list_projects()
                if projects:
                    if self.long_term:
                        await self.long_term.save_projects(projects)
                    session_context["current_project_id"] = str(projects[0].get("id_string") or projects[0].get("id"))
                    session_context["current_project_name"] = projects[0].get("name", "")
                    names = ", ".join(f"**{p.get('name')}**" for p in projects)
                    return f"I found these projects: {names}\n\nAsk me to **show tasks**, **list members**, or **check workload** for any of them."
                return "No projects found in your Zoho account."

        except Exception as e:
            logger.exception("QueryAgent error")
            return f"Sorry, I ran into an error: {str(e)}"
