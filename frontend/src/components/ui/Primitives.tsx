import React from "react";
import type { ComplaintCategory, ComplaintStatus, PriorityLevel } from "../../types/api";
import { CATEGORY_LABELS, STATUS_LABELS } from "../../lib/format";

export function CivicLogo({ compact = false }: { compact?: boolean }) {
  return (
    <div className="inline-flex items-center gap-2.5 select-none">
      <svg
        width="28"
        height="28"
        viewBox="0 0 28 28"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        className="shrink-0"
      >
        <rect width="28" height="28" rx="6" fill="#53665A" />
        <path d="M7 9H13V10.5H8.5V19.5H13V21H7V9Z" fill="#F6F5F0" />
        <path d="M15 9H21V21H15V19.5H19.5V10.5H15V9Z" fill="#D9A441" />
        <rect x="12.5" y="13.5" width="3" height="3" fill="#F6F5F0" />
      </svg>
      {!compact && (
        <div className="leading-none">
          <span className="font-display font-bold text-[15px] tracking-tight text-[#202A27] block">
            CivicLens <span className="text-[#53665A]">AI</span>
          </span>
          <span className="text-[10px] uppercase tracking-[0.12em] text-[#727873] block mt-0.5">
            Civic Infrastructure
          </span>
        </div>
      )}
    </div>
  );
}

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "ghost" | "danger";
  size?: "sm" | "md" | "lg";
  loading?: boolean;
}

export function Button({
  variant = "primary",
  size = "md",
  loading = false,
  disabled,
  className = "",
  children,
  ...props
}: ButtonProps) {
  const base =
    "inline-flex items-center justify-center gap-2 font-medium rounded-md transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#53665A] focus-visible:ring-offset-2 focus-visible:ring-offset-[#F6F5F0] disabled:opacity-50 disabled:cursor-not-allowed";

  const variants: Record<NonNullable<ButtonProps["variant"]>, string> = {
    primary: "bg-[#53665A] text-white hover:bg-[#435349] border border-transparent",
    secondary: "bg-[#FFFFFF] text-[#202A27] hover:bg-[#EFECE4] border border-[#E5E5DF]",
    ghost: "bg-transparent text-[#202A27] hover:bg-[#EFECE4] border border-transparent",
    danger: "bg-[#B94B43] text-white hover:bg-[#9E3E37] border border-transparent",
  };

  const sizes: Record<NonNullable<ButtonProps["size"]>, string> = {
    sm: "min-h-[40px] sm:min-h-[36px] px-3 text-xs",
    md: "min-h-[44px] px-4 text-sm",
    lg: "min-h-[48px] px-5 text-sm",
  };

  return (
    <button
      className={`${base} ${variants[variant]} ${sizes[size]} ${className}`}
      disabled={disabled || loading}
      {...props}
    >
      {loading && (
        <span
          className="w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin shrink-0"
          aria-hidden="true"
        />
      )}
      {children}
    </button>
  );
}

export function SurfaceCard({
  children,
  className = "",
  ...props
}: React.HTMLAttributes<HTMLDivElement> & {
  children: React.ReactNode;
}) {
  return (
    <div className={`bg-[#FFFFFF] border border-[#E5E5DF] rounded-lg ${className}`} {...props}>
      {children}
    </div>
  );
}

export function StatusBadge({ status }: { status: ComplaintStatus }) {
  const styles: Record<ComplaintStatus, string> = {
    pending: "bg-[#F8F3E6] text-[#8F641D] border-[#E7D8B1]",
    in_progress: "bg-[#EEF2EF] text-[#3F5347] border-[#CED8D1]",
    resolved: "bg-[#EAF3ED] text-[#2F5F42] border-[#C5DEC9]",
    rejected: "bg-[#F7ECEB] text-[#953B34] border-[#E6C5C2]",
  };
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded text-xs font-medium border whitespace-nowrap ${styles[status]}`}
    >
      {STATUS_LABELS[status]}
    </span>
  );
}

export function PriorityBadge({ priority }: { priority: PriorityLevel }) {
  const styles: Record<PriorityLevel, string> = {
    Critical: "bg-[#F7ECEB] text-[#B94B43] border-[#E4BEBB]",
    High: "bg-[#F8F1E2] text-[#C28A32] border-[#E6D1A8]",
    Medium: "bg-[#EEF2EF] text-[#53665A] border-[#CFD8D2]",
    Low: "bg-[#F6F5F0] text-[#727873] border-[#E5E5DF]",
  };
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium border whitespace-nowrap ${styles[priority]}`}
    >
      {priority}
    </span>
  );
}

export function CategoryBadge({ category }: { category: ComplaintCategory }) {
  return (
    <span className="inline-flex items-center px-2.5 py-0.5 rounded text-xs font-medium bg-[#F6F5F0] text-[#202A27] border border-[#E5E5DF] whitespace-nowrap">
      {CATEGORY_LABELS[category]}
    </span>
  );
}

export function Skeleton({ className = "h-5 w-full" }: { className?: string }) {
  return <div className={`animate-pulse bg-[#EAE8E0] rounded ${className}`} aria-hidden="true" />;
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon?: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="bg-[#FFFFFF] border border-[#E5E5DF] rounded-lg px-6 py-12 text-center">
      {icon && (
        <div className="w-10 h-10 rounded-md bg-[#F6F5F0] border border-[#E5E5DF] text-[#53665A] mx-auto mb-3 flex items-center justify-center">
          {icon}
        </div>
      )}
      <h3 className="font-display font-semibold text-base text-[#202A27]">{title}</h3>
      <p className="text-sm text-[#727873] max-w-md mx-auto mt-1">{description}</p>
      {action && <div className="mt-5 flex justify-center">{action}</div>}
    </div>
  );
}

export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel = "Confirm",
  danger = false,
  loading = false,
  onConfirm,
  onCancel,
}: {
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  danger?: boolean;
  loading?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  if (!open) return null;
  return (
    <div
      className="fixed inset-0 z-50 bg-[#202A27]/40 flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="confirm-dialog-title"
    >
      <div className="bg-[#FFFFFF] border border-[#E5E5DF] rounded-lg max-w-md w-full p-5 shadow-md">
        <h3 id="confirm-dialog-title" className="font-display font-semibold text-lg text-[#202A27]">
          {title}
        </h3>
        <p className="text-sm text-[#727873] mt-2 leading-relaxed">{description}</p>
        <div className="mt-5 flex flex-col-reverse sm:flex-row sm:justify-end gap-2">
          <Button variant="secondary" onClick={onCancel} disabled={loading} className="w-full sm:w-auto">
            Cancel
          </Button>
          <Button
            variant={danger ? "danger" : "primary"}
            onClick={onConfirm}
            loading={loading}
            className="w-full sm:w-auto"
          >
            {confirmLabel}
          </Button>
        </div>
      </div>
    </div>
  );
}
