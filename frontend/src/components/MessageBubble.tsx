"use client";
import ReactMarkdown from "react-markdown";

interface Props {
  role: "user" | "assistant";
  content: string;
  timestamp?: string;
}

export default function MessageBubble({ role, content, timestamp }: Props) {
  const isUser = role === "user";

  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"} mb-5 items-end gap-2.5`}>
      {!isUser && (
        <div className="w-8 h-8 rounded-full bg-gradient-to-br from-indigo-500 to-indigo-700 flex items-center justify-center text-xs font-bold shrink-0 shadow-md shadow-indigo-900/30">
          AI
        </div>
      )}

      <div className={`flex flex-col ${isUser ? "items-end" : "items-start"} max-w-[78%]`}>
        <div
          className={`px-4 py-3 rounded-2xl text-sm leading-relaxed shadow-sm ${
            isUser
              ? "bg-indigo-600 text-white rounded-br-sm"
              : "bg-slate-800 border border-slate-700/50 text-slate-100 rounded-bl-sm"
          }`}
        >
          {isUser ? (
            <p className="whitespace-pre-wrap break-words">{content}</p>
          ) : (
            <ReactMarkdown
              components={{
                p: ({ children }) => <p className="mb-2 last:mb-0 leading-relaxed">{children}</p>,
                ul: ({ children }) => <ul className="list-none pl-0 mb-2 space-y-1">{children}</ul>,
                ol: ({ children }) => <ol className="list-decimal pl-4 mb-2 space-y-1">{children}</ol>,
                li: ({ children }) => (
                  <li className="flex items-start gap-1.5 text-slate-200">
                    <span className="text-indigo-400 mt-0.5 shrink-0">•</span>
                    <span>{children}</span>
                  </li>
                ),
                strong: ({ children }) => (
                  <strong className="font-semibold text-white">{children}</strong>
                ),
                code: ({ children, className }) => {
                  const isBlock = className?.includes("language-");
                  return isBlock ? (
                    <code className="block bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-xs font-mono overflow-x-auto my-2 text-green-400">
                      {children}
                    </code>
                  ) : (
                    <code className="bg-slate-700 px-1.5 py-0.5 rounded text-xs font-mono text-indigo-300">
                      {children}
                    </code>
                  );
                },
                pre: ({ children }) => <>{children}</>,
                h3: ({ children }) => (
                  <h3 className="font-semibold text-white text-sm mt-3 mb-1.5 border-b border-slate-700 pb-1">{children}</h3>
                ),
                blockquote: ({ children }) => (
                  <blockquote className="border-l-2 border-indigo-500 pl-3 text-slate-400 italic my-2">{children}</blockquote>
                ),
              }}
            >
              {content}
            </ReactMarkdown>
          )}
        </div>
        {timestamp && (
          <span className="text-xs text-slate-600 mt-1 px-1">{timestamp}</span>
        )}
      </div>

      {isUser && (
        <div className="w-8 h-8 rounded-full bg-slate-700 flex items-center justify-center text-xs font-bold shrink-0">
          You
        </div>
      )}
    </div>
  );
}
