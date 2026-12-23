import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  ArrowUpDown,
  ClipboardList,
  Eye,
  PlusCircle,
  Search,
  Trash2,
} from "lucide-react";
import { api, ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import type {
  ComplaintCategory,
  ComplaintResponse,
  ComplaintStatus,
  PriorityLevel,
} from "../types/api";
import {
  CATEGORY_LABELS,
  PRIORITY_ORDER,
  formatConfidence,
  formatDateTime,
  resolveUploadUrl,
} from "../lib/format";
import { AppShell } from "../components/layout/AppShell";
import {
  Button,
  CategoryBadge,
  ConfirmDialog,
  EmptyState,
  PriorityBadge,
  Skeleton,
  StatusBadge,
  SurfaceCard,
} from "../components/ui/Primitives";

const PAGE_SIZE = 10;

export function ComplaintsListPage() {
  const { user } = useAuth();
  const { pushToast } = useToast();
  const [searchParams] = useSearchParams();

  const [items, setItems] = useState<ComplaintResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState<ComplaintCategory | "all">("all");
  const [statusFilter, setStatusFilter] = useState<ComplaintStatus | "all">("all");
  const [priorityFilter, setPriorityFilter] = useState<PriorityLevel | "all">("all");
  const [mineOnly, setMineOnly] = useState(searchParams.get("mine") === "true");
  const [sortBy, setSortBy] = useState<"newest" | "oldest" | "priority">("newest");
  const [page, setPage] = useState(1);

  const [deleteTarget, setDeleteTarget] = useState<ComplaintResponse | null>(null);
  const [deleting, setDeleting] = useState(false);

  const loadComplaints = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.listComplaints({
        category: categoryFilter === "all" ? undefined : categoryFilter,
        status: statusFilter === "all" ? undefined : statusFilter,
        priority: priorityFilter === "all" ? undefined : priorityFilter,
        mine_only: mineOnly,
        limit: 100,
      });
      setItems(res.items);
      setPage(1);
    } catch {
      setError("Failed to fetch complaints from backend.");
    } finally {
      setLoading(false);
    }
  }, [categoryFilter, statusFilter, priorityFilter, mineOnly]);

  useEffect(() => {
    void loadComplaints();
  }, [loadComplaints]);

  const filteredAndSorted = useMemo(() => {
    const q = search.trim().toLowerCase();
    const matched = q
      ? items.filter(
          (c) =>
            c.title.toLowerCase().includes(q) ||
            c.description.toLowerCase().includes(q) ||
            (c.location.ward || "").toLowerCase().includes(q) ||
            (c.location.address || "").toLowerCase().includes(q) ||
            c.id.toLowerCase().includes(q)
        )
      : items;

    return [...matched].sort((a, b) => {
      if (sortBy === "oldest") {
        return new Date(a.created_at).getTime() - new Date(b.created_at).getTime();
      }
      if (sortBy === "priority") {
        return PRIORITY_ORDER[b.priority] - PRIORITY_ORDER[a.priority];
      }
      return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
    });
  }, [items, search, sortBy]);

  const totalPages = Math.max(1, Math.ceil(filteredAndSorted.length / PAGE_SIZE));
  const pagedItems = filteredAndSorted.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  const quickStatusUpdate = async (id: string, status: ComplaintStatus) => {
    try {
      const updated = await api.updateComplaintStatus(id, { status });
      setItems((prev) => prev.map((c) => (c.id === id ? updated : c)));
      pushToast({ kind: "success", title: "Status updated" });
    } catch (err) {
      pushToast({
        kind: "error",
        title: "Status update failed",
        message: err instanceof ApiError ? err.message : "Permission error",
      });
    }
  };

  const confirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await api.deleteComplaint(deleteTarget.id);
      setItems((prev) => prev.filter((c) => c.id !== deleteTarget.id));
      pushToast({ kind: "success", title: "Complaint deleted" });
    } catch (err) {
      pushToast({
        kind: "error",
        title: "Delete failed",
        message: err instanceof ApiError ? err.message : "Unable to delete.",
      });
    } finally {
      setDeleting(false);
      setDeleteTarget(null);
    }
  };

  return (
    <AppShell
      title="Complaint Management"
      subtitle="Search, filter, prioritize, and audit civic complaints across departments."
      actions={
        <Link to="/report" className="w-full sm:w-auto">
          <Button className="w-full sm:w-auto">
            <PlusCircle className="w-4 h-4" />
            New Complaint
          </Button>
        </Link>
      }
    >
      {/* Filters Bar */}
      <SurfaceCard className="p-4 mb-5 space-y-3">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          <div className="relative sm:col-span-2 lg:col-span-2">
            <Search className="w-4 h-4 text-[#727873] absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="search"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder="Search title, ward, street, or ID..."
              aria-label="Search complaints"
              className="w-full min-h-[44px] pl-9 pr-3 text-sm bg-[#FFFFFF] border border-[#E5E5DF] rounded-md focus:outline-none focus:border-[#53665A]"
            />
          </div>

          <select
            aria-label="Filter by category"
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value as ComplaintCategory | "all")}
            className="min-h-[44px] px-3 text-sm bg-[#FFFFFF] border border-[#E5E5DF] rounded-md focus:outline-none focus:border-[#53665A]"
          >
            <option value="all">All Categories</option>
            {Object.entries(CATEGORY_LABELS).map(([k, label]) => (
              <option key={k} value={k}>
                {label}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as ComplaintStatus | "all")}
            className="min-h-[44px] px-3 text-sm bg-[#FFFFFF] border border-[#E5E5DF] rounded-md focus:outline-none focus:border-[#53665A]"
          >
            <option value="all">All Statuses</option>
            <option value="pending">Pending Review</option>
            <option value="in_progress">In Progress</option>
            <option value="resolved">Resolved</option>
            <option value="rejected">Closed / Rejected</option>
          </select>

          <select
            aria-label="Filter by priority"
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value as PriorityLevel | "all")}
            className="min-h-[44px] px-3 text-sm bg-[#FFFFFF] border border-[#E5E5DF] rounded-md focus:outline-none focus:border-[#53665A]"
          >
            <option value="all">All Priorities</option>
            <option value="Critical">Critical</option>
            <option value="High">High</option>
            <option value="Medium">Medium</option>
            <option value="Low">Low</option>
          </select>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-[#E5E5DF] text-xs">
          <div className="flex flex-wrap items-center gap-3">
            <label className="inline-flex items-center gap-2 cursor-pointer min-h-[36px]">
              <input
                type="checkbox"
                checked={mineOnly}
                onChange={(e) => setMineOnly(e.target.checked)}
                className="w-4 h-4 accent-[#53665A]"
              />
              <span className="text-[#202A27] font-medium">My submissions only</span>
            </label>
            <span className="text-[#727873] tabular-nums">
              {filteredAndSorted.length} matching record(s)
            </span>
          </div>

          <div className="flex items-center gap-2">
            <ArrowUpDown className="w-3.5 h-3.5 text-[#727873]" />
            <select
              aria-label="Sort complaints"
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as "newest" | "oldest" | "priority")}
              className="min-h-[36px] px-2.5 text-xs bg-[#F6F5F0] border border-[#E5E5DF] rounded-md"
            >
              <option value="newest">Newest First</option>
              <option value="oldest">Oldest First</option>
              <option value="priority">Highest Priority</option>
            </select>
          </div>
        </div>
      </SurfaceCard>

      {error && (
        <div className="mb-4 bg-[#F7ECEB] border border-[#E4BEBB] text-[#953B34] rounded-md px-4 py-3 text-sm">
          {error}
        </div>
      )}

      {loading ? (
        <div className="space-y-3">
          <Skeleton className="h-20" />
          <Skeleton className="h-20" />
          <Skeleton className="h-20" />
        </div>
      ) : pagedItems.length === 0 ? (
        <EmptyState
          icon={<ClipboardList className="w-5 h-5" />}
          title="No complaints match current filters"
          description="Try clearing search keywords or switching category/status filters."
        />
      ) : (
        <>
          {/* Mobile Cards View (< md) */}
          <div className="md:hidden space-y-3">
            {pagedItems.map((c) => {
              const thumb = resolveUploadUrl(c.image_path);
              return (
                <SurfaceCard key={c.id} className="p-4 space-y-3">
                  <div className="flex items-start gap-3">
                    {thumb && (
                      <img
                        src={thumb}
                        alt={c.title}
                        className="w-16 h-16 rounded object-cover border border-[#E5E5DF] shrink-0"
                      />
                    )}
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-1.5 mb-1">
                        <StatusBadge status={c.status} />
                        <PriorityBadge priority={c.priority} />
                      </div>
                      <h3 className="font-display font-semibold text-sm text-[#202A27] line-clamp-2">
                        {c.title}
                      </h3>
                    </div>
                  </div>

                  <div className="text-xs text-[#727873] space-y-1">
                    <p>
                      <strong className="text-[#202A27] font-medium">Category:</strong>{" "}
                      {CATEGORY_LABELS[c.category]}
                    </p>
                    <p>
                      <strong className="text-[#202A27] font-medium">Location:</strong>{" "}
                      {c.location.ward || c.location.address || c.location.city}
                    </p>
                    {c.ai_summary && (
                      <p className="tabular-nums">
                        <strong className="text-[#202A27] font-medium">AI:</strong>{" "}
                        {c.ai_summary.detection_count} detection(s) (
                        {formatConfidence(c.ai_summary.top_confidence)})
                      </p>
                    )}
                  </div>

                  <div className="pt-2 border-t border-[#E5E5DF] flex flex-wrap gap-2">
                    <Link to={`/complaints/${c.id}`} className="flex-1">
                      <Button variant="secondary" size="sm" className="w-full">
                        <Eye className="w-3.5 h-3.5" />
                        Inspect Details
                      </Button>
                    </Link>
                    {user?.role === "admin" && (
                      <Button
                        variant="danger"
                        size="sm"
                        aria-label="Delete complaint"
                        onClick={() => setDeleteTarget(c)}
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </Button>
                    )}
                  </div>
                </SurfaceCard>
              );
            })}
          </div>

          {/* Desktop & Tablet Table View (>= md) */}
          <SurfaceCard className="hidden md:block overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-sm">
                <thead>
                  <tr className="bg-[#F6F5F0] border-b border-[#E5E5DF] text-xs font-semibold text-[#727873] uppercase tracking-wider">
                    <th className="py-3 px-4">Complaint</th>
                    <th className="py-3 px-3">Category</th>
                    <th className="py-3 px-3">AI Signal</th>
                    <th className="py-3 px-3">Priority</th>
                    <th className="py-3 px-3">Status</th>
                    <th className="py-3 px-3">Logged</th>
                    <th className="py-3 px-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E5E5DF]">
                  {pagedItems.map((c) => {
                    const thumb = resolveUploadUrl(c.image_path);
                    return (
                      <tr key={c.id} className="hover:bg-[#F6F5F0]/60 transition-colors">
                        <td className="py-3 px-4 max-w-xs">
                          <div className="flex items-center gap-3">
                            {thumb ? (
                              <img
                                src={thumb}
                                alt=""
                                className="w-10 h-10 rounded object-cover border border-[#E5E5DF] shrink-0"
                              />
                            ) : (
                              <div className="w-10 h-10 rounded bg-[#F6F5F0] border border-[#E5E5DF] shrink-0" />
                            )}
                            <div className="min-w-0">
                              <Link
                                to={`/complaints/${c.id}`}
                                className="font-medium text-[#202A27] hover:text-[#53665A] block truncate"
                              >
                                {c.title}
                              </Link>
                              <span className="text-xs text-[#727873] block truncate">
                                {c.location.ward || c.location.address || c.location.city}
                              </span>
                            </div>
                          </div>
                        </td>
                        <td className="py-3 px-3">
                          <CategoryBadge category={c.category} />
                        </td>
                        <td className="py-3 px-3 text-xs tabular-nums text-[#727873]">
                          {c.ai_summary
                            ? `${c.ai_summary.detection_count} det (${formatConfidence(
                                c.ai_summary.top_confidence
                              )})`
                            : "No image scan"}
                        </td>
                        <td className="py-3 px-3">
                          <PriorityBadge priority={c.priority} />
                        </td>
                        <td className="py-3 px-3">
                          {user?.role === "admin" ? (
                            <select
                              aria-label={`Update status for ${c.title}`}
                              value={c.status}
                              onChange={(e) =>
                                void quickStatusUpdate(c.id, e.target.value as ComplaintStatus)
                              }
                              className="min-h-[36px] px-2 text-xs bg-[#FFFFFF] border border-[#E5E5DF] rounded"
                            >
                              <option value="pending">Pending</option>
                              <option value="in_progress">In Progress</option>
                              <option value="resolved">Resolved</option>
                              <option value="rejected">Rejected</option>
                            </select>
                          ) : (
                            <StatusBadge status={c.status} />
                          )}
                        </td>
                        <td className="py-3 px-3 text-xs text-[#727873] tabular-nums whitespace-nowrap">
                          {formatDateTime(c.created_at)}
                        </td>
                        <td className="py-3 px-4 text-right whitespace-nowrap">
                          <div className="inline-flex items-center gap-1.5">
                            <Link to={`/complaints/${c.id}`}>
                              <Button variant="secondary" size="sm">
                                Open
                              </Button>
                            </Link>
                            {user?.role === "admin" && (
                              <Button
                                variant="ghost"
                                size="sm"
                                aria-label={`Delete ${c.title}`}
                                onClick={() => setDeleteTarget(c)}
                                className="text-[#B94B43] hover:bg-[#F7ECEB]"
                              >
                                <Trash2 className="w-4 h-4" />
                              </Button>
                            )}
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </SurfaceCard>

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="mt-4 flex items-center justify-between text-xs text-[#727873]">
              <span className="tabular-nums">
                Page {page} of {totalPages}
              </span>
              <div className="flex items-center gap-2">
                <Button
                  variant="secondary"
                  size="sm"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => p - 1)}
                >
                  Previous
                </Button>
                <Button
                  variant="secondary"
                  size="sm"
                  disabled={page >= totalPages}
                  onClick={() => setPage((p) => p + 1)}
                >
                  Next
                </Button>
              </div>
            </div>
          )}
        </>
      )}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete complaint?"
        description={
          deleteTarget
            ? `Permanently delete "${deleteTarget.title}" from the registry?`
            : ""
        }
        confirmLabel="Delete"
        danger
        loading={deleting}
        onConfirm={() => void confirmDelete()}
        onCancel={() => setDeleteTarget(null)}
      />
    </AppShell>
  );
}
