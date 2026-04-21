from typing import Any
from collections import defaultdict


class ShortTermMemory:
    """In-process session memory. Stores per-session context and message history."""

    def __init__(self):
        self._store: dict[str, dict[str, Any]] = defaultdict(lambda: {
            "messages": [],
            "current_project_id": None,
            "current_project_name": None,
            "current_task_id": None,
            "current_task_name": None,
        })

    def get_context(self, session_id: str) -> dict[str, Any]:
        return self._store[session_id]

    def set_context(self, session_id: str, key: str, value: Any):
        self._store[session_id][key] = value

    def add_message(self, session_id: str, role: str, content: str):
        self._store[session_id]["messages"].append({"role": role, "content": content})

    def get_messages(self, session_id: str) -> list[dict]:
        return self._store[session_id]["messages"]

    def set_pending_action(self, session_id: str, action: dict | None):
        self._store[session_id]["pending_action"] = action

    def get_pending_action(self, session_id: str) -> dict | None:
        return self._store[session_id].get("pending_action")

    def clear_session(self, session_id: str):
        if session_id in self._store:
            del self._store[session_id]


# Singleton
short_term_memory = ShortTermMemory()
