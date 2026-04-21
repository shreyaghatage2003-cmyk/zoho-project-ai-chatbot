from backend.agents.graph import run_graph
from backend.agents.action_agent import ActionAgent
from backend.memory.short_term import ShortTermMemory
from backend.memory.long_term import LongTermMemory
from backend.zoho.client import ZohoClient


class Supervisor:
    def __init__(self, short_term: ShortTermMemory):
        self.short_term = short_term

    async def handle_message(self, message, session_id, user_id, zoho_client, long_term_memory):
        self.short_term.add_message(session_id, "user", message)
        session_context = self.short_term.get_context(session_id)
        result = await run_graph(
            message=message, session_id=session_id, user_id=user_id,
            session_context=session_context, zoho=zoho_client, long_term=long_term_memory,
        )
        response_text = result.get("response", "")
        awaiting = result.get("awaiting_confirmation", False)
        pending_action = result.get("pending_action")
        updated_ctx = result.get("session_context", {})
        for key in ("current_project_id", "current_project_name", "current_task_id", "current_task_name"):
            if updated_ctx.get(key):
                self.short_term.set_context(session_id, key, updated_ctx[key])
        if awaiting and pending_action:
            self.short_term.set_pending_action(session_id, pending_action)
            self.short_term.add_message(session_id, "assistant", response_text)
            return {"message": response_text, "type": "confirmation_required", "pending_action": pending_action}
        self.short_term.add_message(session_id, "assistant", response_text)
        return {"message": response_text, "type": "response", "pending_action": None}

    async def handle_confirmation(self, session_id, confirmed, zoho_client):
        pending = self.short_term.get_pending_action(session_id)
        if not pending:
            return {"message": "No pending action found.", "type": "response", "pending_action": None}
        self.short_term.set_pending_action(session_id, None)
        if not confirmed:
            self.short_term.add_message(session_id, "assistant", "Action cancelled.")
            return {"message": "Action cancelled. No changes were made.", "type": "cancelled", "pending_action": None}
        session_context = self.short_term.get_context(session_id)
        agent = ActionAgent(zoho_client)
        result = await agent.execute(pending, session_context)
        self.short_term.add_message(session_id, "assistant", result)
        return {"message": result, "type": "response", "pending_action": None}
