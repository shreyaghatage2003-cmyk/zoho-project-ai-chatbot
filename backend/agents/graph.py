from __future__ import annotations
from typing import TypedDict, Optional
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage
from backend.memory.long_term import LongTermMemory
from backend.config import get_settings

ACTION_KEYWORDS = {
    "delete", "remove", "create", "add", "make", "new task",
    "update", "edit", "change", "assign", "modify", "set",
    "mark", "complete", "close", "finish", "move", "cancel",
}


def _is_action(message: str) -> bool:
    lower = message.lower()
    return any(kw in lower for kw in ACTION_KEYWORDS)


class AgentState(TypedDict):
    session_id: str
    user_id: int
    message: str
    response: str
    intent: str
    pending_action: Optional[dict]
    awaiting_confirmation: bool
    session_context: dict


async def restore_long_term_context(session_context: dict, long_term: LongTermMemory):
    """Load persisted user context into the current session if not already set."""
    if session_context.get("current_project_id"):
        return  # already set in this session

    lt_data = await long_term.get_all()
    if lt_data.get("last_project_id"):
        session_context["current_project_id"] = lt_data["last_project_id"]
        session_context["current_project_name"] = lt_data.get("last_project_name", "")
    if lt_data.get("last_task_id"):
        session_context["current_task_id"] = lt_data["last_task_id"]
        session_context["current_task_name"] = lt_data.get("last_task_name", "")


async def save_long_term_context(session_context: dict, long_term: LongTermMemory):
    """Persist current session context to DB for next login."""
    if session_context.get("current_project_id"):
        await long_term.set("last_project_id", session_context["current_project_id"])
        await long_term.set("last_project_name", session_context.get("current_project_name", ""))
    if session_context.get("current_task_id"):
        await long_term.set("last_task_id", session_context["current_task_id"])
        await long_term.set("last_task_name", session_context.get("current_task_name", ""))


async def run_graph(
    message: str,
    session_id: str,
    user_id: int,
    session_context: dict,
    zoho,
    long_term: LongTermMemory,
) -> dict:
    # Restore long-term memory into session on first message
    await restore_long_term_context(session_context, long_term)

    # Route
    if _is_action(message):
        intent = "action"
    else:
        settings = get_settings()
        llm = ChatGroq(
            model="llama-3.3-70b-versatile",
            api_key=settings.groq_api_key,
            temperature=0,
        )
        result = await llm.ainvoke([HumanMessage(content=(
            "Reply with ONE word only — 'query' or 'action'.\n"
            "action = create/update/delete/assign/change anything\n"
            "query = list/show/get/find information\n\n"
            f"Message: {message}"
        ))])
        intent = "action" if "action" in result.content.strip().lower() else "query"

    if intent == "query":
        from backend.agents.query_agent import QueryAgent
        agent = QueryAgent(zoho, long_term)
        response = await agent.run(message, session_context)
        await save_long_term_context(session_context, long_term)
        return {
            "response": response,
            "awaiting_confirmation": False,
            "pending_action": None,
            "session_context": session_context,
        }
    else:
        from backend.agents.action_agent import ActionAgent
        agent = ActionAgent(zoho, long_term)
        intent_data = await agent.parse_intent(message, session_context)
        response = (
            f"I'm about to: **{intent_data.get('description', 'perform an action')}**\n\n"
            "Do you want to proceed?"
        )
        return {
            "response": response,
            "awaiting_confirmation": True,
            "pending_action": intent_data,
            "session_context": session_context,
        }
