import { useAuthStore } from "../store/authStore";
import { X } from "lucide-react";

export function ToastContainer() {
  const { toasts, removeToast } = useAuthStore();
  if (!toasts.length) return null;

  return (
    <div className="fixed bottom-4 right-4 z-50 flex flex-col gap-2">
      {toasts.map((t) => {
        const bg =
          t.type === "error"
            ? "border-red-300 bg-red-50 text-red-900"
            : t.type === "success"
            ? "border-emerald-300 bg-emerald-50 text-emerald-900"
            : "border-slate-300 bg-white text-slate-900";
        return (
          <div
            key={t.id}
            className={`flex items-center justify-between gap-3 rounded-lg border px-4 py-3 text-sm shadow-md ${bg}`}
          >
            <span>{t.message}</span>
            <button
              type="button"
              aria-label="Dismiss notification"
              onClick={() => removeToast(t.id)}
              className="text-slate-500 hover:text-slate-800"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        );
      })}
    </div>
  );
}
