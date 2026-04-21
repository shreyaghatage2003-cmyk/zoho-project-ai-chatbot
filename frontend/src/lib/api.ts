// Always call backend directly on port 8000
// (Next.js rewrite proxy doesn't handle redirects well with Turbopack)
const BACKEND = "http://localhost:8000";

export interface ChatResponse {
  message: string;
  type: "response" | "confirmation_required" | "cancelled";
  pending_action?: {
    action: string;
    params: Record<string, unknown>;
    description: string;
  } | null;
  session_id: string;
}

export interface User {
  id: number;
  zoho_user_id: string;
  email: string;
  name: string;
}

export async function checkAuth(): Promise<User | null> {
  try {
    const res = await fetch(`${BACKEND}/auth/me`, {
      credentials: "include",
      cache: "no-store",
    });
    if (!res.ok) return null;
    return res.json();
  } catch {
    return null;
  }
}

export async function sendMessage(message: string, sessionId: string): Promise<ChatResponse> {
  const res = await fetch(`${BACKEND}/chat`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, session_id: sessionId }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error((err as { detail?: string }).detail || "Failed to send message");
  }
  return res.json();
}

export async function confirmAction(sessionId: string, confirmed: boolean): Promise<ChatResponse> {
  const res = await fetch(`${BACKEND}/chat/confirm`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, confirmed }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error((err as { detail?: string }).detail || "Failed to confirm action");
  }
  return res.json();
}

export async function getMemory(): Promise<{
  last_project_id: string | null;
  last_project_name: string | null;
  last_task_id: string | null;
  last_task_name: string | null;
}> {
  try {
    const res = await fetch(`${BACKEND}/chat/memory`, {
      credentials: "include",
      cache: "no-store",
    });
    if (!res.ok) return { last_project_id: null, last_project_name: null, last_task_id: null, last_task_name: null };
    return res.json();
  } catch {
    return { last_project_id: null, last_project_name: null, last_task_id: null, last_task_name: null };
  }
}

export async function logout(): Promise<void> {
  await fetch(`${BACKEND}/auth/logout`, { method: "POST", credentials: "include" });
}
