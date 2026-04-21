from pydantic import BaseModel
from typing import Optional


class ChatRequest(BaseModel):
    message: str
    session_id: str


class ConfirmRequest(BaseModel):
    session_id: str
    confirmed: bool


class PendingAction(BaseModel):
    action: str
    params: dict
    description: str


class ChatResponse(BaseModel):
    message: str
    type: str  # "response" | "confirmation_required" | "cancelled"
    pending_action: Optional[PendingAction] = None
    session_id: str
