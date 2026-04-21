"use client";
import { useState, useRef, useEffect, useCallback } from "react";
import { v4 as uuidv4 } from "uuid";
import MessageBubble from "./MessageBubble";
import ConfirmDialog from "./ConfirmDialog";
import { sendMessage, confirmAction, logout, getMemory, type ChatResponse } from "@/lib/api";

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
}

interface PendingAction {
  action: string;
  params: Record<string, unknown>;
  description: string;
}

interface Props {
  userName: string;
}

const SUGGESTIONS = [
  "What projects do I have?",
  "Show tasks for my first project",
  "Who has the most tasks?",
  "Create a task called API Integration",
];

export default function ChatWindow({ userName }: Props) {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: "welcome",
      role: "assistant",
      content: `Hi **${userName}**! I'm your Zoho Projects AI assistant.\n\nI can help you query projects, list tasks, check team workload, and take actions like creating or updating tasks — with your confirmation before anything changes.`,
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [confirmLoading, setConfirmLoading] = useState(false);
  const [pendingAction, setPendingAction] = useState<PendingAction | null>(null);
  const [showSuggestions, setShowSuggestions] = useState(true);
  const [sessionId] = useState(() => uuidv4());
  const bottomRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    // Load long-term memory and update welcome message
    getMemory().then((mem) => {
      if (mem.last_project_name) {
        setMessages([{
          id: "welcome",
          role: "assistant",
          content: `Welcome back **${userName}**! 👋\n\nLast time you were working on project **${mem.last_project_name}**${mem.last_task_name ? ` and task **${mem.last_task_name}**` : ""}.\n\nI've restored your context — just ask me anything!`,
        }]);
      }
    });
  }, [userName]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, pendingAction, loading]);

  // Auto-resize textarea
  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 128)}px`;
  }, [input]);

  const addMessage = useCallback((role: "user" | "assistant", content: string) => {
    setMessages((prev) => [...prev, { id: uuidv4(), role, content }]);
  }, []);

  const handleResponse = useCallback((res: ChatResponse) => {
    addMessage("assistant", res.message);
    if (res.type === "confirmation_required" && res.pending_action) {
      setPendingAction(res.pending_action);
    } else {
      setPendingAction(null);
    }
  }, [addMessage]);

  const handleSend = useCallback(async (text?: string) => {
    const msg = (text ?? input).trim();
    if (!msg || loading) return;
    setInput("");
    setShowSuggestions(false);
    addMessage("user", msg);
    setLoading(true);
    try {
      const res = await sendMessage(msg, sessionId);
      handleResponse(res);
    } catch (e: unknown) {
      addMessage("assistant", `⚠️ ${e instanceof Error ? e.message : "Something went wrong. Please try again."}`);
    } finally {
      setLoading(false);
      textareaRef.current?.focus();
    }
  }, [input, loading, sessionId, addMessage, handleResponse]);

  const handleConfirm = useCallback(async (confirmed: boolean) => {
    setConfirmLoading(true);
    setPendingAction(null);
    try {
      const res = await confirmAction(sessionId, confirmed);
      handleResponse(res);
    } catch (e: unknown) {
      addMessage("assistant", `⚠️ ${e instanceof Error ? e.message : "Something went wrong."}`);
    } finally {
      setConfirmLoading(false);
    }
  }, [sessionId, addMessage, handleResponse]);

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleLogout = async () => {
    await logout();
    window.location.href = "/";
  };

  return (
    <div className="flex flex-col h-screen bg-gray-950">
      {/* Header */}
      <header className="flex items-center justify-between px-5 py-3 bg-gray-900 border-b border-gray-800 shrink-0">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-indigo-600 flex items-center justify-center font-bold text-sm shadow">
            Z
          </div>
          <div>
            <p className="font-semibold text-sm text-white leading-tight">Zoho Projects AI</p>
            <p className="text-xs text-gray-400 leading-tight">{userName}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-green-400 animate-pulse" title="Connected" />
          <button
            onClick={handleLogout}
            className="text-xs text-gray-400 hover:text-white transition-colors px-3 py-1.5 rounded-lg hover:bg-gray-800"
          >
            Sign out
          </button>
        </div>
      </header>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-5 space-y-1">
        {messages.map((msg) => (
          <MessageBubble key={msg.id} role={msg.role} content={msg.content} />
        ))}

        {/* Suggestion chips — shown only at start */}
        {showSuggestions && messages.length === 1 && (
          <div className="flex flex-wrap gap-2 pt-2 pb-1">
            {SUGGESTIONS.map((s) => (
              <button
                key={s}
                onClick={() => handleSend(s)}
                className="text-xs px-3 py-1.5 rounded-full bg-gray-800 hover:bg-gray-700 text-gray-300 hover:text-white border border-gray-700 transition-colors"
              >
                {s}
              </button>
            ))}
          </div>
        )}

        {/* Typing indicator */}
        {loading && (
          <div className="flex justify-start items-end gap-2 mb-1">
            <div className="w-7 h-7 rounded-full bg-indigo-600 flex items-center justify-center text-xs font-bold shrink-0">
              AI
            </div>
            <div className="bg-gray-800 px-4 py-3 rounded-2xl rounded-bl-sm">
              <div className="flex gap-1 items-center">
                <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce [animation-delay:0ms]" />
                <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce [animation-delay:150ms]" />
                <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce [animation-delay:300ms]" />
              </div>
            </div>
          </div>
        )}

        {/* HIL Confirmation */}
        {pendingAction && !loading && (
          <ConfirmDialog
            pendingAction={pendingAction}
            onConfirm={() => handleConfirm(true)}
            onCancel={() => handleConfirm(false)}
            loading={confirmLoading}
          />
        )}

        <div ref={bottomRef} />
      </div>

      {/* Input area */}
      <div className="shrink-0 px-4 pb-4 pt-2 bg-gray-950 border-t border-gray-800">
        <div className="flex gap-2 items-end bg-gray-800 rounded-2xl px-4 py-2.5 focus-within:ring-1 focus-within:ring-indigo-500 transition-all">
          <textarea
            ref={textareaRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask about your projects or request an action…"
            rows={1}
            disabled={loading || confirmLoading}
            className="flex-1 bg-transparent resize-none outline-none text-sm text-gray-100 placeholder-gray-500 py-0.5 disabled:opacity-50"
            style={{ scrollbarWidth: "none", maxHeight: "128px" }}
          />
          <button
            onClick={() => handleSend()}
            disabled={loading || confirmLoading || !input.trim()}
            className="w-8 h-8 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 disabled:cursor-not-allowed flex items-center justify-center transition-colors shrink-0"
            aria-label="Send message"
          >
            <svg className="w-4 h-4 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 12L3.269 3.126A59.768 59.768 0 0121.485 12 59.77 59.77 0 013.27 20.876L5.999 12zm0 0h7.5" />
            </svg>
          </button>
        </div>
        <p className="text-center text-xs text-gray-600 mt-1.5">
          Enter to send · Shift+Enter for new line
        </p>
      </div>
    </div>
  );
}
