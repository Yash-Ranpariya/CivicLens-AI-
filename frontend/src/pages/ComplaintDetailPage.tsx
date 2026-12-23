import { Suspense, lazy, useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, MapPin, ShieldAlert, Trash2 } from "lucide-react";
import { api, ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import type { AIDetectResponse, ComplaintResponse, ComplaintStatus } from "../types/api";
import { formatDateTime, resolveUploadUrl } from "../lib/format";
import { AppShell } from "../components/layout/AppShell";
import {
  Button,
  CategoryBadge,
  ConfirmDialog,
  PriorityBadge,
  Skeleton,
  StatusBadge,
  SurfaceCard,
} from "../components/ui/Primitives";
import { AnnotatedImageViewer } from "../components/ai/AnnotatedImageViewer";

const ComplaintMap = lazy(() =>
  import("../components/map/ComplaintMap").then((m) => ({ default: m.ComplaintMap }))
);

export function ComplaintDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { pushToast } = useToast();

  const [complaint, setComplaint] = useState<ComplaintResponse | null>(null);
  const [prediction, setPrediction] = useState<AIDetectResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [newStatus, setNewStatus] = useState<ComplaintStatus>("in_progress");
  const [resolutionNote, setResolutionNote] = useState("");
  const [updating, setUpdating] = useState(false);
  const [confirmDeleteOpen, setConfirmDeleteOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const loadRecord = useCallback(async () => {
    if (!id) return;
    setLoading(true);
    setError(null);
    try {
      const c = await api.getComplaint(id);
      setComplaint(c);
      setNewStatus(c.status);
      setResolutionNote(c.resolution_note || "");
      if (c.ai_prediction_id) {
        try {
          const pred = await api.getPredictionById(c.ai_prediction_id);
          setPrediction(pred);
        } catch {
          setPrediction(null);
        }
      } else {
        setPrediction(null);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load complaint details.");
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    void loadRecord();
  }, [loadRecord]);

  const handleStatusSave = async () => {
    if (!complaint) return;
    setUpdating(true);
    try {
      const updated = await api.updateComplaintStatus(complaint.id, {
        status: newStatus,
        resolution_note: resolutionNote.trim() || undefined,
      });
      setComplaint(updated);
      pushToast({ kind: "success", title: "Complaint status updated" });
    } catch (err) {
      pushToast({
        kind: "error",
        title: "Update failed",
        message: err instanceof ApiError ? err.message : "Unable to update status.",
      });
    } finally {
      setUpdating(false);
    }
  };

  const handleDelete = async () => {
    if (!complaint) return;
    setDeleting(true);
    try {
      await api.deleteComplaint(complaint.id);
      pushToast({ kind: "success", title: "Complaint deleted" });
      navigate("/complaints");
    } catch (err) {
      pushToast({
        kind: "error",
        title: "Delete failed",
        message: err instanceof ApiError ? err.message : "Unable to remove record.",
      });
    } finally {
      setDeleting(false);
      setConfirmDeleteOpen(false);
    }
  };

  const hasCoords =
    typeof complaint?.location?.latitude === "number" &&
    typeof complaint?.location?.longitude === "number";

  return (
    <AppShell
      title={complaint ? complaint.title : "Complaint Record"}
      subtitle={complaint ? `Record ID: ${complaint.id}` : undefined}
      actions={
        <Link to="/complaints">
          <Button variant="secondary" size="sm">
            <ArrowLeft className="w-4 h-4" />
            All Complaints
          </Button>
        </Link>
      }
    >
      {loading ? (
        <div className="space-y-4">
          <Skeleton className="h-32" />
          <Skeleton className="h-72" />
        </div>
      ) : error || !complaint ? (
        <SurfaceCard className="p-6 text-sm text-[#B94B43]">
          {error || "Complaint not found."}
        </SurfaceCard>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          <div className="lg:col-span-8 space-y-6">
            <SurfaceCard className="p-5 space-y-4">
              <div className="flex flex-wrap items-center gap-2">
                <StatusBadge status={complaint.status} />
                <PriorityBadge priority={complaint.priority} />
                <CategoryBadge category={complaint.category} />
              </div>

              <p className="text-sm text-[#202A27] leading-relaxed whitespace-pre-line">
                {complaint.description}
              </p>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-3 border-t border-[#E5E5DF] text-xs">
                <div>
                  <span className="text-[#727873] block">Location</span>
                  <span className="font-medium text-[#202A27] mt-0.5 block">
                    {[complaint.location.address, complaint.location.ward, complaint.location.city]
                      .filter(Boolean)
                      .join(", ")}
                  </span>
                </div>
                <div>
                  <span className="text-[#727873] block">Submitted</span>
                  <span className="font-medium text-[#202A27] tabular-nums mt-0.5 block">
                    {formatDateTime(complaint.created_at)}
                  </span>
                </div>
                <div>
                  <span className="text-[#727873] block">Last Updated</span>
                  <span className="font-medium text-[#202A27] tabular-nums mt-0.5 block">
                    {formatDateTime(complaint.updated_at)}
                  </span>
                </div>
              </div>
            </SurfaceCard>

            <SurfaceCard className="p-5">
              <h2 className="font-display font-semibold text-base text-[#202A27] mb-3">
                Visual Evidence & AI Detection Output
              </h2>
              <AnnotatedImageViewer
                imageUrl={resolveUploadUrl(complaint.image_path)}
                result={prediction}
              />
            </SurfaceCard>
          </div>

          <div className="lg:col-span-4 space-y-6">
            <SurfaceCard className="p-5 space-y-3">
              <h2 className="font-display font-semibold text-sm text-[#202A27] flex items-center gap-2">
                <ShieldAlert className="w-4 h-4 text-[#53665A]" />
                Severity Assessment
              </h2>
              <div className="flex items-center justify-between text-xs">
                <span className="text-[#727873]">Priority Tier</span>
                <PriorityBadge priority={complaint.priority} />
              </div>
              <div className="flex items-center justify-between text-xs">
                <span className="text-[#727873]">Scoring Engine</span>
                <span className="font-medium text-[#202A27]">{complaint.priority_source}</span>
              </div>
              {complaint.priority_reasons.length > 0 && (
                <ul className="border-t border-[#E5E5DF] pt-2.5 space-y-1 text-xs text-[#727873] list-disc pl-4">
                  {complaint.priority_reasons.map((r, idx) => (
                    <li key={idx}>{r}</li>
                  ))}
                </ul>
              )}
            </SurfaceCard>

            {hasCoords && (
              <SurfaceCard className="p-4 space-y-2.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-[#202A27] flex items-center gap-1.5">
                    <MapPin className="w-3.5 h-3.5 text-[#53665A]" />
                    Geotagged Coordinates
                  </span>
                  <span className="tabular-nums text-[#727873]">
                    {complaint.location.latitude?.toFixed(4)}, {complaint.location.longitude?.toFixed(4)}
                  </span>
                </div>
                <Suspense fallback={<Skeleton className="h-52" />}>
                  <ComplaintMap complaints={[complaint]} selectedId={complaint.id} heightClass="h-52" />
                </Suspense>
              </SurfaceCard>
            )}

            {user?.role === "admin" && (
              <SurfaceCard className="p-5 space-y-4">
                <h2 className="font-display font-semibold text-sm text-[#202A27]">
                  Municipal Admin Triage
                </h2>
                <div>
                  <label htmlFor="adminStatus" className="block text-xs font-medium text-[#202A27] mb-1">
                    Update Status
                  </label>
                  <select
                    id="adminStatus"
                    value={newStatus}
                    onChange={(e) => setNewStatus(e.target.value as ComplaintStatus)}
                    className="w-full min-h-[44px] px-3 text-sm bg-[#FFFFFF] border border-[#E5E5DF] rounded-md focus:outline-none focus:border-[#53665A]"
                  >
                    <option value="pending">Pending Review</option>
                    <option value="in_progress">In Progress</option>
                    <option value="resolved">Resolved</option>
                    <option value="rejected">Closed / Rejected</option>
                  </select>
                </div>

                <div>
                  <label htmlFor="resNote" className="block text-xs font-medium text-[#202A27] mb-1">
                    Resolution / Dispatch Note
                  </label>
                  <textarea
                    id="resNote"
                    rows={3}
                    value={resolutionNote}
                    onChange={(e) => setResolutionNote(e.target.value)}
                    placeholder="Optional field crew update for the citizen..."
                    className="w-full px-3 py-2 text-sm bg-[#FFFFFF] border border-[#E5E5DF] rounded-md focus:outline-none focus:border-[#53665A]"
                  />
                </div>

                <div className="flex flex-col gap-2">
                  <Button loading={updating} onClick={() => void handleStatusSave()} className="w-full">
                    Save Status Update
                  </Button>
                  <Button
                    variant="danger"
                    onClick={() => setConfirmDeleteOpen(true)}
                    className="w-full"
                  >
                    <Trash2 className="w-4 h-4" />
                    Delete Complaint
                  </Button>
                </div>
              </SurfaceCard>
            )}
          </div>
        </div>
      )}

      <ConfirmDialog
        open={confirmDeleteOpen}
        title="Delete complaint record?"
        description="This permanently deletes the complaint from MongoDB. This action cannot be undone."
        confirmLabel="Delete Record"
        danger
        loading={deleting}
        onConfirm={() => void handleDelete()}
        onCancel={() => setConfirmDeleteOpen(false)}
      />
    </AppShell>
  );
}
