"use client";

interface PendingAction {
  action: string;
  params: Record<string, unknown>;
  description: string;
}

interface Props {
  pendingAction: PendingAction;
  onConfirm: () => void;
  onCancel: () => void;
  loading: boolean;
}

const ACTION_CONFIG: Record<string, { label: string; color: string; icon: string }> = {
  create_task: { label: "Create Task", color: "blue", icon: "✚" },
  update_task: { label: "Update Task", color: "amber", icon: "✎" },
  delete_task: { label: "Delete Task", color: "red", icon: "⚠" },
};

export default function ConfirmDialog({ pendingAction, onConfirm, onCancel, loading }: Props) {
  const config = ACTION_CONFIG[pendingAction.action] ?? { label: pendingAction.action, color: "amber", icon: "?" };
  const isDelete = pendingAction.action === "delete_task";
  const paramEntries = Object.entries(pendingAction.params).filter(
    ([k, v]) => v !== null && v !== undefined && v !== "" && !k.includes("_id")
  );

  return (
    <div className="mx-2 mb-4">
      <div className={`rounded-2xl border overflow-hidden ${
        isDelete
          ? "bg-red-950/30 border-red-800/40"
          : "bg-amber-950/30 border-amber-800/40"
      }`}>
        {/* Header */}
        <div className={`px-4 py-3 flex items-center gap-3 border-b ${
          isDelete ? "border-red-800/30 bg-red-900/20" : "border-amber-800/30 bg-amber-900/20"
        }`}>
          <div className={`w-7 h-7 rounded-lg flex items-center justify-center text-sm font-bold ${
            isDelete ? "bg-red-500/20 text-red-400" : "bg-amber-500/20 text-amber-400"
          }`}>
            {config.icon}
          </div>
          <div>
            <p className={`text-sm font-semibold ${isDelete ? "text-red-300" : "text-amber-300"}`}>
              Confirm: {config.label}
            </p>
            <p className="text-xs text-slate-400">This action requires your approval</p>
          </div>
        </div>

        {/* Body */}
        <div className="px-4 py-3">
          <p className="text-slate-200 text-sm leading-relaxed mb-3">{pendingAction.description}</p>

          {paramEntries.length > 0 && (
            <div className="bg-slate-900/60 rounded-xl border border-slate-700/50 overflow-hidden mb-3">
              <div className="px-3 py-1.5 bg-slate-800/50 border-b border-slate-700/50">
                <span className="text-xs text-slate-500 font-medium uppercase tracking-wide">Parameters</span>
              </div>
              <div className="px-3 py-2 space-y-1.5">
                {paramEntries.map(([k, v]) => (
                  <div key={k} className="flex items-start gap-2 text-xs">
                    <span className="text-slate-500 shrink-0 font-mono">{k}:</span>
                    <span className="text-slate-300 break-all">{String(v)}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="flex gap-2">
            <button
              onClick={onConfirm}
              disabled={loading}
              className={`flex-1 py-2 rounded-xl text-sm font-semibold transition-all duration-150 disabled:opacity-50 ${
                isDelete
                  ? "bg-red-600 hover:bg-red-500 active:bg-red-700 text-white"
                  : "bg-indigo-600 hover:bg-indigo-500 active:bg-indigo-700 text-white"
              }`}
            >
              {loading ? (
                <span className="flex items-center justify-center gap-2">
                  <svg className="w-3.5 h-3.5 animate-spin" viewBox="0 0 24 24" fill="none">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
                  </svg>
                  Processing…
                </span>
              ) : (
                isDelete ? "Yes, delete it" : "Yes, proceed"
              )}
            </button>
            <button
              onClick={onCancel}
              disabled={loading}
              className="flex-1 py-2 bg-slate-700 hover:bg-slate-600 active:bg-slate-800 disabled:opacity-50 text-slate-200 text-sm font-semibold rounded-xl transition-all duration-150"
            >
              Cancel
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
