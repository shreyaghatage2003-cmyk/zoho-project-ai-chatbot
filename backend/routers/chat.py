import logging
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.database import get_db
from backend.db.models import User
from backend.auth.middleware import get_current_user
from backend.schemas.chat import ChatRequest, ConfirmRequest, ChatResponse, PendingAction
from backend.zoho.client import ZohoClient
from backend.memory.short_term import short_term_memory
from backend.memory.long_term import LongTermMemory
from backend.agents.graph import run_graph
from backend.agents.action_agent import ActionAgent
from backend.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])


@router.get("/memory", tags=["chat"])
async def get_memory(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Return user's long-term memory — used to show context on login."""
    long_term = LongTermMemory(user.id, db)
    data = await long_term.get_all()
    return {
        "last_project_id": data.get("last_project_id"),
        "last_project_name": data.get("last_project_name"),
        "last_task_id": data.get("last_task_id"),
        "last_task_name": data.get("last_task_name"),
    }


@router.post("", response_model=ChatResponse)
async def chat(
    req: ChatRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    settings = get_settings()
    zoho = ZohoClient(user, db, settings)
    long_term = LongTermMemory(user.id, db)

    short_term_memory.add_message(req.session_id, "user", req.message)
    session_context = short_term_memory.get_context(req.session_id)

    try:
        result = await run_graph(
            message=req.message,
            session_id=req.session_id,
            user_id=user.id,
            session_context=session_context,
            zoho=zoho,
            long_term=long_term,
        )
    except Exception as e:
        logger.exception("Graph execution error")
        error_msg = f"Sorry, I ran into an error: {str(e)}"
        short_term_memory.add_message(req.session_id, "assistant", error_msg)
        return ChatResponse(message=error_msg, type="response", session_id=req.session_id)
    finally:
        await zoho.aclose()

    updated_ctx = result.get("session_context", {})
    for key in ("current_project_id", "current_project_name", "current_task_id", "current_task_name"):
        if updated_ctx.get(key):
            short_term_memory.set_context(req.session_id, key, updated_ctx[key])

    response_text = result["response"]
    awaiting = result.get("awaiting_confirmation", False)
    pending = result.get("pending_action")

    if awaiting and pending:
        short_term_memory.set_pending_action(req.session_id, pending)
        short_term_memory.add_message(req.session_id, "assistant", response_text)
        return ChatResponse(
            message=response_text,
            type="confirmation_required",
            pending_action=PendingAction(**pending),
            session_id=req.session_id,
        )

    short_term_memory.add_message(req.session_id, "assistant", response_text)
    return ChatResponse(message=response_text, type="response", session_id=req.session_id)


@router.post("/confirm", response_model=ChatResponse)
async def confirm_action(
    req: ConfirmRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    pending = short_term_memory.get_pending_action(req.session_id)

    if not pending:
        return ChatResponse(message="No pending action found.", type="response", session_id=req.session_id)

    if not req.confirmed:
        short_term_memory.set_pending_action(req.session_id, None)
        short_term_memory.add_message(req.session_id, "assistant", "Action cancelled.")
        return ChatResponse(message="Action cancelled. No changes were made.", type="cancelled", session_id=req.session_id)

    settings = get_settings()
    zoho = ZohoClient(user, db, settings)
    long_term = LongTermMemory(user.id, db)
    try:
        agent = ActionAgent(zoho, long_term)
        session_context = short_term_memory.get_context(req.session_id)
        result_text = await agent.execute(pending, session_context)
    except Exception as e:
        logger.exception("Action execution error")
        result_text = f"Action failed: {str(e)}"
    finally:
        await zoho.aclose()

    short_term_memory.set_pending_action(req.session_id, None)
    short_term_memory.add_message(req.session_id, "assistant", result_text)
    return ChatResponse(message=result_text, type="response", session_id=req.session_id)
