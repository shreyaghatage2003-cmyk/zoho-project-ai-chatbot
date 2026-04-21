import json
import logging
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage
from backend.agents.tools import build_action_tools
from backend.zoho.client import ZohoClient
from backend.memory.long_term import LongTermMemory
from backend.config import get_settings

logger = logging.getLogger(__name__)

PARSE_PROMPT = """Extract the action intent from this user message about Zoho Projects.
Return ONLY valid JSON with:
- action: one of "create_task", "update_task", "delete_task"
- params: dict of parameters (use names, not IDs — the system will resolve IDs)
- description: human-readable summary

Context: {context}
User message: {message}

For delete/update, use task name in params as "task_name" if no numeric ID is given.
For create, use project name as "project_name" if no numeric ID is given.

Examples:
{{"action": "delete_task", "params": {{"project_name": "Natural language processing", "task_name": "Deployment"}}, "description": "Delete task 'Deployment' from project 'Natural language processing'"}}
{{"action": "create_task", "params": {{"project_name": "Natural language processing", "name": "API Integration"}}, "description": "Create task 'API Integration' in project 'Natural language processing'"}}
{{"action": "update_task", "params": {{"project_name": "Natural language processing", "task_name": "Deployment", "status": "closed"}}, "description": "Mark task 'Deployment' as closed"}}"""


class ActionAgent:
    def __init__(self, zoho: ZohoClient, long_term: LongTermMemory = None):
        settings = get_settings()
        self.llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=settings.groq_api_key, temperature=0)
        self.zoho = zoho
        self.long_term = long_term
        tools = build_action_tools(zoho)
        self.tool_map = {t.name: t for t in tools}

    async def _resolve_ids(self, params: dict, session_context: dict) -> dict:
        """Resolve project_name -> project_id and task_name -> task_id."""
        params = dict(params)

        # Resolve project
        if not params.get("project_id"):
            project_name = params.pop("project_name", None)
            if project_name:
                # First try long-term memory
                if self.long_term:
                    found = await self.long_term.find_project(project_name)
                    if found:
                        params["project_id"] = found["id"]

                # If not in memory, fetch live from Zoho
                if not params.get("project_id"):
                    try:
                        projects = await self.zoho.list_projects()
                        if self.long_term and projects:
                            await self.long_term.save_projects(projects)
                        pname_lower = project_name.lower()
                        for p in projects:
                            name = p.get("name", "")
                            pid = str(p.get("id_string") or p.get("id"))
                            if pname_lower in name.lower() or name.lower() in pname_lower:
                                params["project_id"] = pid
                                break
                    except Exception as e:
                        logger.warning("Could not fetch projects live: %s", e)

            # Fall back to session context
            if not params.get("project_id"):
                params["project_id"] = session_context.get("current_project_id", "")

        # Resolve task
        if not params.get("task_id"):
            task_name = params.pop("task_name", None)
            if task_name and params.get("project_id"):
                # First try long-term memory
                if self.long_term:
                    found = await self.long_term.find_task(params["project_id"], task_name)
                    if found:
                        params["task_id"] = found["id"]

                # If not in memory, fetch live from Zoho and search by name
                if not params.get("task_id"):
                    try:
                        tasks = await self.zoho.list_tasks(params["project_id"])
                        # Save to memory for future use
                        if self.long_term and tasks:
                            await self.long_term.save_tasks(params["project_id"], "", tasks)
                        # Find by name (case-insensitive partial match)
                        tname_lower = task_name.lower()
                        for t in tasks:
                            name = t.get("name", "")
                            tid = str(t.get("id_string") or t.get("id"))
                            if tname_lower in name.lower() or name.lower() in tname_lower:
                                params["task_id"] = tid
                                break
                    except Exception as e:
                        logger.warning("Could not fetch tasks live: %s", e)

            if not params.get("task_id"):
                params["task_id"] = session_context.get("current_task_id", "")

        # Always stringify IDs
        for key in ("project_id", "task_id"):
            if key in params:
                params[key] = str(params[key])

        return params

    async def parse_intent(self, message: str, session_context: dict) -> dict:
        context_parts = []
        if session_context.get("current_project_name"):
            context_parts.append(f"Current project: '{session_context.get('current_project_name')}'")
        if session_context.get("current_task_name"):
            context_parts.append(f"Current task: '{session_context.get('current_task_name')}'")

        # Add known project/task names from long-term memory
        if self.long_term:
            project_map = await self.long_term.get("projects_map") or {}
            if project_map:
                names = ", ".join(v["name"] for v in project_map.values())
                context_parts.append(f"Known projects: {names}")
            if session_context.get("current_project_id"):
                task_map = await self.long_term.get_all_tasks(session_context["current_project_id"])
                if task_map:
                    tnames = ", ".join(v["name"] for v in task_map.values())
                    context_parts.append(f"Known tasks: {tnames}")

        recent = session_context.get("messages", [])[-4:]
        if recent:
            history = "\n".join([f"{m['role']}: {m['content'][:150]}" for m in recent])
            context_parts.append(f"Recent chat:\n{history}")

        context_str = "\n".join(context_parts) or "No context"
        prompt = PARSE_PROMPT.format(context=context_str, message=message)
        response = await self.llm.ainvoke([HumanMessage(content=prompt)])

        try:
            text = response.content.strip()
            if "```" in text:
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
            parsed = json.loads(text.strip())
        except Exception:
            parsed = {"action": "unknown", "params": {}, "description": "Could not parse the action."}

        logger.info("Parsed intent: %s", parsed)
        return parsed

    async def execute(self, action_intent: dict, session_context: dict) -> str:
        action = action_intent.get("action", "unknown")
        params = dict(action_intent.get("params", {}))

        # Resolve names to IDs
        params = await self._resolve_ids(params, session_context)
        logger.info("Executing action=%s resolved_params=%s", action, params)

        tool = self.tool_map.get(action)
        if not tool:
            return f"Unknown action '{action}'. Supported: create_task, update_task, delete_task."

        # Validate required params
        if action == "delete_task":
            if not params.get("project_id") or not params.get("task_id") or params.get("task_id") in ("", "None", None):
                return (
                    "I couldn't find that task. Please say **'show tasks'** first to see all task names, then try again with the exact name."
                )
        elif action == "create_task":
            if not params.get("project_id") or not params.get("name"):
                return "I need a project name and task name to create a task."
        elif action == "update_task":
            if not params.get("project_id") or not params.get("task_id"):
                return "I need both project and task name to update."

        try:
            result = await tool.ainvoke(params)
            logger.info("Tool result: %s", result)
            return str(result)
        except Exception as e:
            logger.exception("Tool execution failed")
            return f"Action failed: {str(e)}"
