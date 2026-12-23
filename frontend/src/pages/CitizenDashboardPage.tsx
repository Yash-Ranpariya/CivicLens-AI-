import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Bell,
  Check,
  Clock,
  FileText,
  PlusCircle,
} from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import type { ComplaintResponse, NotificationResponse } from "../types/api";
import { CATEGORY_LABELS, formatDateTime } from "../lib/format";
import { AppShell } from "../components/layout/AppShell";
import {
  Button,
  CategoryBadge,
  EmptyState,
  PriorityBadge,
  Skeleton,
  StatusBadge,
  SurfaceCard,
} from "../components/ui/Primitives";

const TIMELINE_STEPS = [
  { key: "pending", label: "Logged & Triaged" },
  { key: "in_progress", label: "Assigned to Crew" },
  { key: "resolved", label: "Resolved" },
] as const;

export function CitizenDashboardPage() {
  const { user } = useAuth();
  const { pushToast } = useToast();
  const [complaints, setComplaints] = useState<ComplaintResponse[]>([]);
  const [notifications, setNotifications] = useState<NotificationResponse[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [cRes, nRes] = await Promise.all([
        api.listComplaints({ mine_only: true, limit: 50 }),
        api.listNotifications(false),
      ]);
      setComplaints(cRes.items);
      setNotifications(nRes);
      if (cRes.items.length > 0) {
        setSelectedId((prev) => prev || cRes.items[0].id);
      }
    } catch {
      setError("Failed to load citizen dashboard records.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const markRead = async (id: string) => {
    try {
      const updated = await api.markNotificationRead(id);
      setNotifications((prev) => prev.map((n) => (n.id === id ? updated : n)));
    } catch {
      pushToast({ kind: "error", title: "Could not mark notification as read" });
    }
  };

  const pendingCount = complaints.filter((c) => c.status === "pending").length;
  const inProgressCount = complaints.filter((c) => c.status === "in_progress").length;
  const resolvedCount = complaints.filter((c) => c.status === "resolved").length;
  const activeComplaint = complaints.find((c) => c.id === selectedId) || complaints[0] || null;

  const getStepState = (complaint: ComplaintResponse, stepKey: string) => {
    if (complaint.status === "rejected") {
      return stepKey === "pending" ? "done" : "muted";
    }
    const order = ["pending", "in_progress", "resolved"];
    const currIdx = order.indexOf(complaint.status);
    const stepIdx = order.indexOf(stepKey);
    if (stepIdx < currIdx) return "done";
    if (stepIdx === currIdx) return "current";
    return "upcoming";
  };

  return (
    <AppShell
      title={`Welcome back, ${user?.full_name.split(" ")[0] || "Citizen"}`}
      subtitle="Track your submitted infrastructure issues, AI verification results, and ward updates."
      actions={
        <Link to="/report" className="w-full sm:w-auto">
          <Button className="w-full sm:w-auto">
            <PlusCircle className="w-4 h-4" />
            Report a Problem
          </Button>
        </Link>
      }
    >
      {error && (
        <div className="mb-5 bg-[#F7ECEB] border border-[#E4BEBB] text-[#953B34] rounded-md px-4 py-3 text-sm flex items-center justify-between gap-3">
          <span>{error}</span>
          <Button variant="secondary" size="sm" onClick={() => void loadData()}>
            Retry
          </Button>
        </div>
      )}

      {/* Summary Strip */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4 mb-6">
        <SurfaceCard className="p-4">
          <span className="text-xs text-[#727873]">My Total Reports</span>
          <p className="font-display font-bold text-2xl text-[#202A27] tabular-nums mt-1">
            {loading ? "—" : complaints.length}
          </p>
        </SurfaceCard>
        <SurfaceCard className="p-4">
          <span className="text-xs text-[#727873]">Pending Review</span>
          <p className="font-display font-bold text-2xl text-[#C28A32] tabular-nums mt-1">
            {loading ? "—" : pendingCount}
          </p>
        </SurfaceCard>
        <SurfaceCard className="p-4">
          <span className="text-xs text-[#727873]">In Progress</span>
          <p className="font-display font-bold text-2xl text-[#53665A] tabular-nums mt-1">
            {loading ? "—" : inProgressCount}
          </p>
        </SurfaceCard>
        <SurfaceCard className="p-4">
          <span className="text-xs text-[#727873]">Resolved</span>
          <p className="font-display font-bold text-2xl text-[#477B5C] tabular-nums mt-1">
            {loading ? "—" : resolvedCount}
          </p>
        </SurfaceCard>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Recent Complaints + Quick History */}
        <div className="lg:col-span-7 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-display font-semibold text-base text-[#202A27]">
              Recent Submissions
            </h2>
            <Link
              to="/complaints?mine=true"
              className="text-xs font-medium text-[#53665A] hover:underline inline-flex items-center gap-1"
            >
              Full history
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>

          {loading ? (
            <div className="space-y-3">
              <Skeleton className="h-24" />
              <Skeleton className="h-24" />
            </div>
          ) : complaints.length === 0 ? (
            <EmptyState
              icon={<FileText className="w-5 h-5" />}
              title="No civic reports filed yet"
              description="Submit your first pothole, solid waste, or water leakage report with an uploaded photo to receive automatic AI triage."
              action={
                <Link to="/report">
                  <Button>
                    <PlusCircle className="w-4 h-4" />
                    Report an Issue
                  </Button>
                </Link>
              }
            />
          ) : (
            <div className="space-y-2.5">
              {complaints.slice(0, 6).map((item) => {
                const isSelected = activeComplaint?.id === item.id;
                return (
                  <SurfaceCard
                    key={item.id}
                    className={`p-4 transition-colors ${
                      isSelected ? "border-[#53665A] bg-[#FFFFFF]" : "hover:border-[#C9C9C0]"
                    }`}
                  >
                    <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                      <button
                        type="button"
                        onClick={() => setSelectedId(item.id)}
                        className="text-left flex-1 min-w-0 focus:outline-none"
                      >
                        <div className="flex flex-wrap items-center gap-1.5 mb-1.5">
                          <StatusBadge status={item.status} />
                          <PriorityBadge priority={item.priority} />
                          <CategoryBadge category={item.category} />
                        </div>
                        <p className="font-display font-semibold text-sm text-[#202A27] truncate">
                          {item.title}
                        </p>
                        <p className="text-xs text-[#727873] mt-1">
                          {item.location.ward || item.location.address || item.location.city} ·{" "}
                          {formatDateTime(item.created_at)}
                        </p>
                      </button>

                      <Link to={`/complaints/${item.id}`} className="shrink-0">
                        <Button variant="secondary" size="sm" className="w-full sm:w-auto">
                          Details
                        </Button>
                      </Link>
                    </div>
                  </SurfaceCard>
                );
              })}
            </div>
          )}
        </div>

        {/* Status Timeline + Notifications */}
        <div className="lg:col-span-5 space-y-6">
          <SurfaceCard className="p-5">
            <h2 className="font-display font-semibold text-base text-[#202A27] flex items-center gap-2">
              <Clock className="w-4 h-4 text-[#53665A]" />
              Complaint Status Timeline
            </h2>

            {activeComplaint ? (
              <div className="mt-4 space-y-4">
                <div className="pb-3 border-b border-[#E5E5DF]">
                  <p className="text-sm font-semibold text-[#202A27]">{activeComplaint.title}</p>
                  <p className="text-xs text-[#727873] mt-0.5">
                    {CATEGORY_LABELS[activeComplaint.category]} · Updated{" "}
                    {formatDateTime(activeComplaint.updated_at)}
                  </p>
                </div>

                {activeComplaint.status === "rejected" ? (
                  <div className="bg-[#F7ECEB] border border-[#E4BEBB] rounded-md p-3 text-xs text-[#953B34]">
                    This complaint was marked as closed/rejected.
                    {activeComplaint.resolution_note && ` Note: ${activeComplaint.resolution_note}`}
                  </div>
                ) : (
                  <ol className="space-y-3">
                    {TIMELINE_STEPS.map((step) => {
                      const state = getStepState(activeComplaint, step.key);
                      return (
                        <li key={step.key} className="flex items-start gap-3">
                          <span
                            className={`w-5 h-5 rounded-full flex items-center justify-center shrink-0 mt-0.5 text-[11px] font-semibold border ${
                              state === "done"
                                ? "bg-[#477B5C] border-[#477B5C] text-white"
                                : state === "current"
                                ? "bg-[#53665A] border-[#53665A] text-white"
                                : "bg-[#F6F5F0] border-[#E5E5DF] text-[#727873]"
                            }`}
                          >
                            {state === "done" ? <Check className="w-3 h-3" /> : "·"}
                          </span>
                          <div>
                            <p
                              className={`text-sm font-medium ${
                                state === "upcoming" ? "text-[#727873]" : "text-[#202A27]"
                              }`}
                            >
                              {step.label}
                            </p>
                            {state === "current" && activeComplaint.resolution_note && (
                              <p className="text-xs text-[#727873] mt-0.5">
                                Crew note: {activeComplaint.resolution_note}
                              </p>
                            )}
                          </div>
                        </li>
                      );
                    })}
                  </ol>
                )}
              </div>
            ) : (
              <p className="text-xs text-[#727873] mt-3">
                Select or submit a complaint to inspect its resolution progress.
              </p>
            )}
          </SurfaceCard>

          <SurfaceCard id="notifications" className="p-5">
            <div className="flex items-center justify-between mb-3">
              <h2 className="font-display font-semibold text-base text-[#202A27] flex items-center gap-2">
                <Bell className="w-4 h-4 text-[#53665A]" />
                Notifications
              </h2>
              <span className="text-xs text-[#727873] tabular-nums">
                {notifications.filter((n) => !n.is_read).length} unread
              </span>
            </div>

            {notifications.length === 0 ? (
              <p className="text-xs text-[#727873]">
                No notifications yet. You will receive updates when complaints are analyzed or updated.
              </p>
            ) : (
              <div className="divide-y divide-[#E5E5DF]">
                {notifications.slice(0, 6).map((n) => (
                  <div key={n.id} className="py-3 first:pt-0 last:pb-0 flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <p className="text-xs font-semibold text-[#202A27] flex items-center gap-1.5">
                        {!n.is_read && <span className="w-2 h-2 rounded-full bg-[#D9A441] shrink-0" />}
                        {n.title}
                      </p>
                      <p className="text-xs text-[#727873] mt-0.5 leading-relaxed">{n.message}</p>
                      <p className="text-[11px] text-[#727873] mt-1">{formatDateTime(n.created_at)}</p>
                    </div>
                    {!n.is_read && (
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => void markRead(n.id)}
                        className="shrink-0 text-xs"
                      >
                        Mark read
                      </Button>
                    )}
                  </div>
                ))}
              </div>
            )}
          </SurfaceCard>
        </div>
      </div>
    </AppShell>
  );
}
