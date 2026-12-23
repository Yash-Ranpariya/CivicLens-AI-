import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ArrowRight, RefreshCw } from "lucide-react";
import { api } from "../api/client";
import type { ComplaintCategory, ComplaintResponse, PriorityLevel } from "../types/api";
import { CATEGORY_LABELS, formatDateTime, formatShortDate } from "../lib/format";
import { AppShell } from "../components/layout/AppShell";
import {
  Button,
  CategoryBadge,
  PriorityBadge,
  Skeleton,
  StatusBadge,
  SurfaceCard,
} from "../components/ui/Primitives";

export function AdminDashboardPage() {
  const [complaints, setComplaints] = useState<ComplaintResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const first = await api.listComplaints({ skip: 0, limit: 100 });
      let all = [...first.items];
      if (first.total > 100) {
        const rest = await api.listComplaints({ skip: 100, limit: 100 });
        all = all.concat(rest.items);
      }
      setComplaints(all);
    } catch {
      setError("Could not load operational telemetry from MongoDB.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAnalytics();
  }, [loadAnalytics]);

  const statusCounts = useMemo(() => {
    return {
      total: complaints.length,
      pending: complaints.filter((c) => c.status === "pending").length,
      inProgress: complaints.filter((c) => c.status === "in_progress").length,
      resolved: complaints.filter((c) => c.status === "resolved").length,
    };
  }, [complaints]);

  const trendData = useMemo(() => {
    const byDay = new Map<string, { day: string; count: number; resolved: number }>();
    const ordered = [...complaints].sort(
      (a, b) => new Date(a.created_at).getTime() - new Date(b.created_at).getTime()
    );
    for (const c of ordered) {
      const dayKey = new Date(c.created_at).toISOString().slice(0, 10);
      const curr = byDay.get(dayKey) || { day: formatShortDate(dayKey), count: 0, resolved: 0 };
      curr.count += 1;
      if (c.status === "resolved") curr.resolved += 1;
      byDay.set(dayKey, curr);
    }
    return Array.from(byDay.values());
  }, [complaints]);

  const categoryData = useMemo(() => {
    const counts: Record<ComplaintCategory, number> = {
      road_damage: 0,
      garbage: 0,
      water_leakage: 0,
      street_infrastructure: 0,
      other: 0,
    };
    for (const c of complaints) {
      counts[c.category] = (counts[c.category] || 0) + 1;
    }
    return (Object.keys(counts) as ComplaintCategory[]).map((key) => ({
      name: CATEGORY_LABELS[key].replace(" & ", "/"),
      count: counts[key],
    }));
  }, [complaints]);

  const geographicData = useMemo(() => {
    const wardMap = new Map<string, number>();
    for (const c of complaints) {
      const area = c.location.ward?.trim() || c.location.city?.trim() || "Unspecified";
      wardMap.set(area, (wardMap.get(area) || 0) + 1);
    }
    return Array.from(wardMap.entries())
      .map(([area, count]) => ({ area, count }))
      .sort((a, b) => b.count - a.count)
      .slice(0, 6);
  }, [complaints]);

  const priorityData = useMemo(() => {
    const tiers: PriorityLevel[] = ["Critical", "High", "Medium", "Low"];
    return tiers.map((tier) => ({
      tier,
      count: complaints.filter((c) => c.priority === tier).length,
    }));
  }, [complaints]);

  return (
    <AppShell
      title="Municipal Operations Dashboard"
      subtitle="Live complaint intake trends, ward load distribution, and priority queues from MongoDB."
      actions={
        <div className="flex items-center gap-2">
          <Button variant="secondary" size="sm" onClick={() => void loadAnalytics()}>
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh
          </Button>
          <Link to="/complaints">
            <Button size="sm">Manage Queue</Button>
          </Link>
        </div>
      }
    >
      {error && (
        <div className="mb-5 bg-[#F7ECEB] border border-[#E4BEBB] text-[#953B34] rounded-md px-4 py-3 text-sm">
          {error}
        </div>
      )}

      {/* Operational KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4 mb-6">
        <SurfaceCard className="p-4">
          <span className="text-xs text-[#727873]">Total Complaints</span>
          <p className="font-display font-bold text-2xl text-[#202A27] tabular-nums mt-1">
            {loading ? "—" : statusCounts.total}
          </p>
        </SurfaceCard>
        <SurfaceCard className="p-4">
          <span className="text-xs text-[#727873]">Pending Triage</span>
          <p className="font-display font-bold text-2xl text-[#C28A32] tabular-nums mt-1">
            {loading ? "—" : statusCounts.pending}
          </p>
        </SurfaceCard>
        <SurfaceCard className="p-4">
          <span className="text-xs text-[#727873]">In Progress</span>
          <p className="font-display font-bold text-2xl text-[#53665A] tabular-nums mt-1">
            {loading ? "—" : statusCounts.inProgress}
          </p>
        </SurfaceCard>
        <SurfaceCard className="p-4">
          <span className="text-xs text-[#727873]">Resolved Cases</span>
          <p className="font-display font-bold text-2xl text-[#477B5C] tabular-nums mt-1">
            {loading ? "—" : statusCounts.resolved}
          </p>
        </SurfaceCard>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Skeleton className="h-72" />
          <Skeleton className="h-72" />
        </div>
      ) : (
        <div className="space-y-6">
          {/* Trend + Category Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <SurfaceCard className="lg:col-span-7 p-5">
              <h2 className="font-display font-semibold text-base text-[#202A27]">
                Complaint Intake & Resolution Trend
              </h2>
              <p className="text-xs text-[#727873] mb-4">
                Grouped by recorded submission date
              </p>

              {trendData.length === 0 ? (
                <div className="h-56 flex items-center justify-center text-xs text-[#727873] bg-[#F6F5F0] rounded">
                  No complaints recorded yet.
                </div>
              ) : (
                <div className="h-60 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={trendData} margin={{ top: 8, right: 12, left: -18, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E5E5DF" />
                      <XAxis dataKey="day" tick={{ fontSize: 11, fill: "#727873" }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#727873" }} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#FFFFFF",
                          borderColor: "#E5E5DF",
                          fontSize: "12px",
                        }}
                      />
                      <Area
                        type="monotone"
                        dataKey="count"
                        name="Submitted"
                        stroke="#53665A"
                        fill="#53665A"
                        fillOpacity={0.14}
                        strokeWidth={2}
                      />
                      <Area
                        type="monotone"
                        dataKey="resolved"
                        name="Resolved"
                        stroke="#477B5C"
                        fill="#477B5C"
                        fillOpacity={0.12}
                        strokeWidth={2}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              )}
            </SurfaceCard>

            <SurfaceCard className="lg:col-span-5 p-5">
              <h2 className="font-display font-semibold text-base text-[#202A27]">
                Category Distribution
              </h2>
              <p className="text-xs text-[#727873] mb-4">Volume by confirmed infrastructure type</p>

              <div className="h-60 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={categoryData}
                    layout="vertical"
                    margin={{ top: 4, right: 16, left: 20, bottom: 0 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5E5DF" horizontal={false} />
                    <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11, fill: "#727873" }} />
                    <YAxis
                      type="category"
                      dataKey="name"
                      width={118}
                      tick={{ fontSize: 11, fill: "#202A27" }}
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#FFFFFF",
                        borderColor: "#E5E5DF",
                        fontSize: "12px",
                      }}
                    />
                    <Bar dataKey="count" name="Complaints" fill="#53665A" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </SurfaceCard>
          </div>

          {/* Geographic Distribution + Priority Overview */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <SurfaceCard className="lg:col-span-6 p-5">
              <div className="flex items-center justify-between mb-3">
                <h2 className="font-display font-semibold text-base text-[#202A27]">
                  Geographic Distribution
                </h2>
                <Link to="/map" className="text-xs font-medium text-[#53665A] hover:underline">
                  Open Map →
                </Link>
              </div>
              {geographicData.length === 0 ? (
                <p className="text-xs text-[#727873]">No ward/city records logged yet.</p>
              ) : (
                <div className="space-y-3">
                  {geographicData.map((row) => {
                    const pct = statusCounts.total
                      ? Math.round((row.count / statusCounts.total) * 100)
                      : 0;
                    return (
                      <div key={row.area} className="space-y-1">
                        <div className="flex justify-between text-xs">
                          <span className="font-medium text-[#202A27]">{row.area}</span>
                          <span className="tabular-nums text-[#727873]">
                            {row.count} ({pct}%)
                          </span>
                        </div>
                        <div className="h-2 bg-[#F6F5F0] rounded overflow-hidden border border-[#E5E5DF]">
                          <div className="h-full bg-[#53665A]" style={{ width: `${pct}%` }} />
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </SurfaceCard>

            <SurfaceCard className="lg:col-span-6 p-5">
              <h2 className="font-display font-semibold text-base text-[#202A27] mb-3">
                Priority Overview
              </h2>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                {priorityData.map((item) => (
                  <div
                    key={item.tier}
                    className="bg-[#F6F5F0] border border-[#E5E5DF] rounded-md p-3.5"
                  >
                    <PriorityBadge priority={item.tier} />
                    <p className="font-display font-bold text-2xl text-[#202A27] tabular-nums mt-2">
                      {item.count}
                    </p>
                  </div>
                ))}
              </div>
            </SurfaceCard>
          </div>

          {/* Recent Complaint Activity */}
          <SurfaceCard className="p-5">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-display font-semibold text-base text-[#202A27]">
                Recent Complaint Activity
              </h2>
              <Link
                to="/complaints"
                className="text-xs font-medium text-[#53665A] hover:underline inline-flex items-center gap-1"
              >
                View all
                <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>

            {complaints.length === 0 ? (
              <p className="text-xs text-[#727873]">No recent complaints in database.</p>
            ) : (
              <div className="divide-y divide-[#E5E5DF]">
                {complaints.slice(0, 6).map((c) => (
                  <div
                    key={c.id}
                    className="py-3 first:pt-0 last:pb-0 flex flex-col sm:flex-row sm:items-center justify-between gap-2"
                  >
                    <div className="min-w-0">
                      <Link
                        to={`/complaints/${c.id}`}
                        className="text-sm font-medium text-[#202A27] hover:text-[#53665A] truncate block"
                      >
                        {c.title}
                      </Link>
                      <p className="text-xs text-[#727873] mt-0.5">
                        {c.location.ward || c.location.city} · {formatDateTime(c.created_at)}
                      </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5 shrink-0">
                      <CategoryBadge category={c.category} />
                      <PriorityBadge priority={c.priority} />
                      <StatusBadge status={c.status} />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </SurfaceCard>
        </div>
      )}
    </AppShell>
  );
}
