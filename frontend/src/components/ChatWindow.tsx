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
  timestamp: string;
}

interface PendingAction {
  action: string;
  params: Record<string, unknown>;
  description: string;
}

interface Props { userName: string; }

const SUGGESTIONS = [
  { label: "📋 My projects", text: "What projects do I have?" },
  { label: "✅ Show tasks", text: "Show tasks for my first project" },
  { label: "👥 Team workload", text: "Who has the most tasks?" },
  { label: "➕ Create task", text: "Create a task called API Integration" },
];

function getTime() {
  return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export default function ChatWindow({ userName }: Props) {
  const [messages, setMessages] = useState<Message[]>([{
    id: "welcome",
    role: "assistant",
    content: `Hi **${userName}**! I'm your Zoho Projects AI assistant.\n\nI can help you **query projects**, **list tasks**, **check team workload**, and take actions like **creating or updating tasks** — with your confirmation before anything changes.`,
    timestamp: getTime(),
  }]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [confirmLoading, setConfirmLoading] = useState(false);
  const [pendingAction, setPendingAction] = useState<PendingAction | null>(null);
  const [showSuggestions, setShowSuggestions] = useState(true);
  const [sessionId] = useState(() => uuidv4());
  const bottomRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    getMemory().then((mem) => {
      if (mem.last_project_name) {
        setMessages([{
          id: "welcome",
          role: "assistant",
          content: `Welcome back **${userName}**! 👋\n\nI remember you were working on **${mem.last_project_name}**${mem.last_task_name ? ` — task: **${mem.last_task_name}**` : ""}.\n\nYour context has been restored. Just ask me anything!`,
          timestamp: getTime(),
        }]);
      }
    });
  }, [userName]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, pendingAction, loading]);

  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 120)}px`;
  }, [input]);

  const addMessage = useCallback((role: "user" | "assistant", content: string) => {
    setMessages((prev) => [...prev, { id: uuidv4(), role, content, timestamp: getTime() }]);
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

  return (
    <div className="flex h-screen bg-slate-950 overflow-hidden">
      {/* Sidebar */}
      <aside className="hidden lg:flex flex-col w-64 bg-slate-900 border-r border-slate-800 shrink-0">
        <div className="p-4 border-b border-slate-800">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-indigo-600 flex items-center justify-center font-bold text-sm shadow">Z</div>
            <div>
              <p className="text-white text-sm font-semibold leading-tight">Zoho Projects AI</p>
              <p className="text-slate-500 text-xs">AI Assistant</p>
            </div>
          </div>
        </div>

        <div className="p-3 flex-1">
          <p className="text-slate-500 text-xs font-medium uppercase tracking-wide px-2 mb-2">Quick Actions</p>
          <div className="space-y-1">
            {SUGGESTIONS.map((s) => (
              <button
                key={s.text}
                onClick={() => handleSend(s.text)}
                disabled={loading}
                className="w-full text-left px-3 py-2 rounded-lg text-sm text-slate-400 hover:text-white hover:bg-slate-800 transition-colors disabled:opacity-50"
              >
                {s.label}
              </button>
            ))}
          </div>
        </div>

        <div className="p-3 border-t border-slate-800">
          <div className="flex items-center gap-2.5 px-2 py-2 rounded-lg">
            <div className="w-7 h-7 rounded-full bg-indigo-600/20 border border-indigo-500/30 flex items-center justify-center text-xs font-bold text-indigo-400">
              {userName.charAt(0).toUpperCase()}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-white text-xs font-medium truncate">{userName}</p>
              <p className="text-slate-500 text-xs">Zoho Account</p>
            </div>
            <button
              onClick={async () => { await logout(); window.location.href = "/"; }}
              className="text-slate-500 hover:text-white transition-colors p-1 rounded"
              title="Sign out"
            >
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M15.75 9V5.25A2.25 2.25 0 0013.5 3h-6a2.25 2.25 0 00-2.25 2.25v13.5A2.25 2.25 0 007.5 21h6a2.25 2.25 0 002.25-2.25V15m3 0l3-3m0 0l-3-3m3 3H9" />
              </svg>
            </button>
          </div>
        </div>
      </aside>

      {/* Main chat */}
      <div className="flex flex-col flex-1 min-w-0">
        {/* Mobile header */}
        <header className="lg:hidden flex items-center justify-between px-4 py-3 bg-slate-900 border-b border-slate-800 shrink-0">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-indigo-600 flex items-center justify-center font-bold text-sm">Z</div>
            <p className="text-white text-sm font-semibold">Zoho Projects AI</p>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-green-400 animate-pulse" />
            <button
              onClick={async () => { await logout(); window.location.href = "/"; }}
              className="text-xs text-slate-400 hover:text-white px-3 py-1.5 rounded-lg hover:bg-slate-800 transition-colors"
            >
              Sign out
            </button>
          </div>
        </header>

        {/* Chat header */}
        <div className="hidden lg:flex items-center justify-between px-6 py-3 border-b border-slate-800 bg-slate-900/50 shrink-0">
          <div>
            <p className="text-white text-sm font-semibold">Chat</p>
            <p className="text-slate-500 text-xs">Ask anything about your Zoho Projects</p>
          </div>
          <div className="flex items-center gap-1.5 text-xs text-slate-500">
            <span className="w-1.5 h-1.5 rounded-full bg-green-400 animate-pulse" />
            Connected
          </div>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto px-4 lg:px-6 py-6">
          {messages.map((msg) => (
            <MessageBubble key={msg.id} role={msg.role} content={msg.content} timestamp={msg.timestamp} />
          ))}

          {/* Suggestion chips — first load only */}
          {showSuggestions && messages.length === 1 && (
            <div className="flex flex-wrap gap-2 mt-2 mb-4">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s.text}
                  onClick={() => handleSend(s.text)}
                  className="text-xs px-3 py-1.5 rounded-full bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white border border-slate-700 hover:border-slate-600 transition-all"
                >
                  {s.label}
                </button>
              ))}
            </div>
          )}

          {/* Typing indicator */}
          {loading && (
            <div className="flex items-end gap-2.5 mb-5">
              <div className="w-8 h-8 rounded-full bg-gradient-to-br from-indigo-500 to-indigo-700 flex items-center justify-center text-xs font-bold shrink-0">AI</div>
              <div className="bg-slate-800 border border-slate-700/50 px-4 py-3 rounded-2xl rounded-bl-sm">
                <div className="flex gap-1 items-center h-4">
                  <span className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce [animation-delay:0ms]" />
                  <span className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce [animation-delay:150ms]" />
                  <span className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce [animation-delay:300ms]" />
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

        {/* Input */}
        <div className="shrink-0 px-4 lg:px-6 pb-5 pt-3 border-t border-slate-800 bg-slate-950">
          <div className="flex gap-3 items-end bg-slate-900 border border-slate-700 rounded-2xl px-4 py-3 focus-within:border-indigo-500/50 focus-within:ring-1 focus-within:ring-indigo-500/20 transition-all">
            <textarea
              ref={textareaRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); handleSend(); }
              }}
              placeholder="Ask about your projects or request an action…"
              rows={1}
              disabled={loading || confirmLoading}
              className="flex-1 bg-transparent resize-none outline-none text-sm text-slate-100 placeholder-slate-500 py-0.5 disabled:opacity-50"
              style={{ scrollbarWidth: "none", maxHeight: "120px" }}
            />
            <button
              onClick={() => handleSend()}
              disabled={loading || confirmLoading || !input.trim()}
              className="w-9 h-9 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-30 disabled:cursor-not-allowed flex items-center justify-center transition-all shrink-0 shadow-md shadow-indigo-900/30"
              aria-label="Send"
            >
              <svg className="w-4 h-4 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M6 12L3.269 3.126A59.768 59.768 0 0121.485 12 59.77 59.77 0 013.27 20.876L5.999 12zm0 0h7.5" />
              </svg>
            </button>
          </div>
          <p className="text-center text-xs text-slate-600 mt-2">
            Enter to send · Shift+Enter for new line
          </p>
        </div>
      </div>
    </div>
  );
}
