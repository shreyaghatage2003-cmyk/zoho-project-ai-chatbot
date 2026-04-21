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

const ACTION_LABELS: Record<string, string> = {
  create_task: "Create Task",
  update_task: "Update Task",
  delete_task: "Delete Task",
};

export default function ConfirmDialog({ pendingAction, onConfirm, onCancel, loading }: Props) {
  const label = ACTION_LABELS[pendingAction.action] ?? pendingAction.action;
  const paramEntries = Object.entries(pendingAction.params).filter(([, v]) => v !== null && v !== undefined && v !== "");

  return (
    <div className="mx-2 mb-3 p-4 bg-amber-950/40 border border-amber-600/40 rounded-xl">
      <div className="flex items-start gap-3 mb-3">
        <div className="w-8 h-8 rounded-lg bg-amber-500/20 flex items-center justify-center shrink-0 mt-0.5">
          <span className="text-amber-400 text-base">⚠️</span>
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-amber-300 font-semibold text-sm">{label} — Confirm</p>
          <p className="text-gray-300 text-sm mt-1 leading-relaxed">{pendingAction.description}</p>

          {paramEntries.length > 0 && (
            <div className="mt-2 bg-gray-900/60 rounded-lg px-3 py-2 text-xs space-y-1">
              {paramEntries.map(([k, v]) => (
                <div key={k} className="flex gap-2">
                  <span className="text-gray-500 shrink-0">{k}:</span>
                  <span className="text-gray-300 break-all">{String(v)}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="flex gap-2 ml-11">
        <button
          onClick={onConfirm}
          disabled={loading}
          className="px-4 py-1.5 bg-green-600 hover:bg-green-500 active:bg-green-700 disabled:opacity-50 text-white text-sm rounded-lg font-medium transition-colors"
        >
          {loading ? (
            <span className="flex items-center gap-1.5">
              <svg className="w-3 h-3 animate-spin" viewBox="0 0 24 24" fill="none">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
              </svg>
              Processing…
            </span>
          ) : "Yes, proceed"}
        </button>
        <button
          onClick={onCancel}
          disabled={loading}
          className="px-4 py-1.5 bg-gray-700 hover:bg-gray-600 active:bg-gray-800 disabled:opacity-50 text-white text-sm rounded-lg font-medium transition-colors"
        >
          Cancel
        </button>
      </div>
    </div>
  );
}
