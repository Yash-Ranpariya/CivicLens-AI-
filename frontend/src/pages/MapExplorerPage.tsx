import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { MapPin } from "lucide-react";
import { api } from "../api/client";
import type { ComplaintCategory, ComplaintResponse, ComplaintStatus } from "../types/api";
import { CATEGORY_LABELS, formatDateTime, resolveUploadUrl } from "../lib/format";
import { AppShell } from "../components/layout/AppShell";
import {
  Button,
  CategoryBadge,
  PriorityBadge,
  StatusBadge,
  SurfaceCard,
} from "../components/ui/Primitives";
import { ComplaintMap } from "../components/map/ComplaintMap";

export function MapExplorerPage() {
  const [complaints, setComplaints] = useState<ComplaintResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [categoryFilter, setCategoryFilter] = useState<ComplaintCategory | "all">("all");
  const [statusFilter, setStatusFilter] = useState<ComplaintStatus | "all">("all");
  const [selected, setSelected] = useState<ComplaintResponse | null>(null);

  const loadMapData = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.listComplaints({
        category: categoryFilter === "all" ? undefined : categoryFilter,
        status: statusFilter === "all" ? undefined : statusFilter,
        limit: 100,
      });
      setComplaints(res.items);
      const firstGeo = res.items.find(
        (c) => typeof c.location.latitude === "number" && typeof c.location.longitude === "number"
      );
      setSelected(firstGeo || null);
    } finally {
      setLoading(false);
    }
  }, [categoryFilter, statusFilter]);

  useEffect(() => {
    void loadMapData();
  }, [loadMapData]);

  const geoComplaints = useMemo(
    () =>
      complaints.filter(
        (c) => typeof c.location.latitude === "number" && typeof c.location.longitude === "number"
      ),
    [complaints]
  );

  return (
    <AppShell
      title="Interactive Infrastructure Map"
      subtitle="Geotagged complaint markers rendered on OpenStreetMap from verified coordinates."
    >
      <SurfaceCard className="p-4 mb-5">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 items-center">
          <select
            aria-label="Map category filter"
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value as ComplaintCategory | "all")}
            className="min-h-[44px] px-3 text-sm bg-[#FFFFFF] border border-[#E5E5DF] rounded-md"
          >
            <option value="all">All Categories</option>
            {Object.entries(CATEGORY_LABELS).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>

          <select
            aria-label="Map status filter"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as ComplaintStatus | "all")}
            className="min-h-[44px] px-3 text-sm bg-[#FFFFFF] border border-[#E5E5DF] rounded-md"
          >
            <option value="all">All Statuses</option>
            <option value="pending">Pending</option>
            <option value="in_progress">In Progress</option>
            <option value="resolved">Resolved</option>
            <option value="rejected">Rejected</option>
          </select>

          <div className="text-xs text-[#727873] sm:text-right tabular-nums">
            {loading
              ? "Loading markers..."
              : `${geoComplaints.length} geotagged marker(s) of ${complaints.length} record(s)`}
          </div>
        </div>
      </SurfaceCard>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-8">
          <ComplaintMap
            complaints={geoComplaints}
            selectedId={selected?.id}
            onSelectComplaint={(c) => setSelected(c)}
            heightClass="h-[340px] sm:h-[480px] lg:h-[540px]"
          />
          {!loading && geoComplaints.length === 0 && (
            <p className="text-xs text-[#727873] mt-2">
              No matching complaints contain verified latitude/longitude coordinates. Submit a report with GPS or map pinning to populate markers.
            </p>
          )}
        </div>

        <SurfaceCard className="lg:col-span-4 p-5 space-y-4">
          <h2 className="font-display font-semibold text-base text-[#202A27] flex items-center gap-2">
            <MapPin className="w-4 h-4 text-[#53665A]" />
            Selected Complaint Panel
          </h2>

          {selected ? (
            <div className="space-y-3">
              {selected.image_path && (
                <img
                  src={resolveUploadUrl(selected.image_path) || ""}
                  alt={selected.title}
                  className="w-full h-44 object-cover rounded border border-[#E5E5DF]"
                />
              )}
              <div className="flex flex-wrap gap-1.5">
                <StatusBadge status={selected.status} />
                <PriorityBadge priority={selected.priority} />
                <CategoryBadge category={selected.category} />
              </div>
              <h3 className="font-display font-semibold text-sm text-[#202A27]">
                {selected.title}
              </h3>
              <p className="text-xs text-[#727873] leading-relaxed">{selected.description}</p>
              <div className="text-xs text-[#727873] pt-2 border-t border-[#E5E5DF] space-y-1">
                <p>
                  <strong className="text-[#202A27]">Address:</strong>{" "}
                  {[selected.location.address, selected.location.ward, selected.location.city]
                    .filter(Boolean)
                    .join(", ")}
                </p>
                <p className="tabular-nums">
                  <strong className="text-[#202A27]">GPS:</strong>{" "}
                  {selected.location.latitude?.toFixed(5)}, {selected.location.longitude?.toFixed(5)}
                </p>
                <p className="tabular-nums">
                  <strong className="text-[#202A27]">Logged:</strong>{" "}
                  {formatDateTime(selected.created_at)}
                </p>
              </div>
              <Link to={`/complaints/${selected.id}`} className="block pt-1">
                <Button className="w-full" size="sm">
                  Open Full Inspection Record
                </Button>
              </Link>
            </div>
          ) : (
            <p className="text-xs text-[#727873]">
              Select any pin on the map to inspect its evidence photo, AI summary, and resolution details.
            </p>
          )}
        </SurfaceCard>
      </div>
    </AppShell>
  );
}
