import React, { createContext, useCallback, useContext, useState } from "react";
import { CheckCircle2, AlertTriangle, XCircle, X } from "lucide-react";

type ToastKind = "success" | "warning" | "error" | "info";

interface ToastItem {
  id: string;
  kind: ToastKind;
  title: string;
  message?: string;
}

interface ToastContextValue {
  pushToast: (toast: Omit<ToastItem, "id">) => void;
}

const ToastContext = createContext<ToastContextValue | null>(null);

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  const dismiss = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const pushToast = useCallback(
    (toast: Omit<ToastItem, "id">) => {
      const id = `${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
      setToasts((prev) => [...prev.slice(-3), { ...toast, id }]);
      setTimeout(() => {
        dismiss(id);
      }, 4500);
    },
    [dismiss]
  );

  return (
    <ToastContext.Provider value={{ pushToast }}>
      {children}
      <div
        aria-live="polite"
        className="fixed bottom-20 right-4 left-4 sm:left-auto sm:bottom-5 sm:w-96 z-50 flex flex-col gap-2 pointer-events-none"
      >
        {toasts.map((t) => (
          <div
            key={t.id}
            role="status"
            className="pointer-events-auto bg-[#FFFFFF] border border-[#E5E5DF] rounded-md shadow-sm px-4 py-3 flex items-start gap-3 transition-all"
          >
            {t.kind === "success" && <CheckCircle2 className="w-5 h-5 text-[#477B5C] shrink-0 mt-0.5" />}
            {t.kind === "warning" && <AlertTriangle className="w-5 h-5 text-[#C28A32] shrink-0 mt-0.5" />}
            {t.kind === "error" && <XCircle className="w-5 h-5 text-[#B94B43] shrink-0 mt-0.5" />}
            {t.kind === "info" && <CheckCircle2 className="w-5 h-5 text-[#53665A] shrink-0 mt-0.5" />}
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-[#202A27]">{t.title}</p>
              {t.message && <p className="text-xs text-[#727873] mt-0.5 break-words">{t.message}</p>}
            </div>
            <button
              type="button"
              onClick={() => dismiss(t.id)}
              aria-label="Dismiss notification"
              className="text-[#727873] hover:text-[#202A27] p-1 min-w-[32px] min-h-[32px] inline-flex items-center justify-center rounded"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast(): ToastContextValue {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error("useToast must be used inside ToastProvider");
  return ctx;
}
