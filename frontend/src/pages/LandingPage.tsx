import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  CheckCircle2,
  ClipboardCheck,
  Layers,
  MapPin,
  Menu,
  ScanSearch,
  ShieldCheck,
  X,
} from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import type { PublicStatsResponse } from "../types/api";
import { Button, CivicLogo, Skeleton, SurfaceCard } from "../components/ui/Primitives";

export function LandingPage() {
  const { user } = useAuth();
  const [stats, setStats] = useState<PublicStatsResponse | null>(null);
  const [statsError, setStatsError] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  useEffect(() => {
    let active = true;
    api
      .getPublicStats()
      .then((res) => {
        if (active) setStats(res);
      })
      .catch(() => {
        if (active) setStatsError(true);
      });
    return () => {
      active = false;
    };
  }, []);

  const portalTarget = user?.role === "admin" ? "/admin" : "/dashboard";

  return (
    <div className="min-h-screen bg-[#F6F5F0] text-[#202A27]">
      {/* Minimal Navigation Bar */}
      <header className="sticky top-0 z-30 bg-[#F6F5F0]/95 backdrop-blur-sm border-b border-[#E5E5DF]">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
          <Link to="/" className="focus:outline-none">
            <CivicLogo />
          </Link>

          <nav aria-label="Landing Navigation" className="hidden md:flex items-center gap-7 text-sm text-[#727873]">
            <a href="#workflow" className="hover:text-[#202A27] transition-colors">
              How It Works
            </a>
            <a href="#categories" className="hover:text-[#202A27] transition-colors">
              Categories
            </a>
            <a href="#ai-detection" className="hover:text-[#202A27] transition-colors">
              AI Verification
            </a>
            <a href="#telemetry" className="hover:text-[#202A27] transition-colors">
              Platform Status
            </a>
          </nav>

          <div className="hidden md:flex items-center gap-2.5">
            {user ? (
              <Link to={portalTarget}>
                <Button size="sm">Open Workspace</Button>
              </Link>
            ) : (
              <>
                <Link to="/login">
                  <Button variant="ghost" size="sm">
                    Sign In
                  </Button>
                </Link>
                <Link to="/register">
                  <Button size="sm">Report an Issue</Button>
                </Link>
              </>
            )}
          </div>

          <button
            type="button"
            onClick={() => setMobileMenuOpen((v) => !v)}
            aria-label="Toggle navigation menu"
            className="md:hidden min-w-[44px] min-h-[44px] rounded-md border border-[#E5E5DF] bg-[#FFFFFF] inline-flex items-center justify-center text-[#202A27]"
          >
            {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>

        {mobileMenuOpen && (
          <div className="md:hidden bg-[#FFFFFF] border-t border-[#E5E5DF] px-4 py-4 space-y-2">
            <a
              href="#workflow"
              onClick={() => setMobileMenuOpen(false)}
              className="block py-2.5 text-sm font-medium text-[#202A27]"
            >
              How It Works
            </a>
            <a
              href="#categories"
              onClick={() => setMobileMenuOpen(false)}
              className="block py-2.5 text-sm font-medium text-[#202A27]"
            >
              Issue Categories
            </a>
            <a
              href="#ai-detection"
              onClick={() => setMobileMenuOpen(false)}
              className="block py-2.5 text-sm font-medium text-[#202A27]"
            >
              AI Verification
            </a>
            <div className="pt-3 border-t border-[#E5E5DF] flex flex-col gap-2">
              {user ? (
                <Link to={portalTarget} onClick={() => setMobileMenuOpen(false)}>
                  <Button className="w-full">Open Workspace</Button>
                </Link>
              ) : (
                <>
                  <Link to="/login" onClick={() => setMobileMenuOpen(false)}>
                    <Button variant="secondary" className="w-full">
                      Sign In
                    </Button>
                  </Link>
                  <Link to="/register" onClick={() => setMobileMenuOpen(false)}>
                    <Button className="w-full">Create Citizen Account</Button>
                  </Link>
                </>
              )}
            </div>
          </div>
        )}
      </header>

      {/* Editorial Hero Section */}
      <section className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 pt-8 pb-14 sm:pt-12 sm:pb-16">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-12 items-center">
          <div className="lg:col-span-6 space-y-5">
            <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#53665A]">
              Municipal Infrastructure Reporting & Triage
            </p>
            <h1 className="font-display font-bold text-3xl sm:text-4xl lg:text-[42px] leading-[1.14] text-[#202A27]">
              Structured civic issue reporting backed by verified visual inspection.
            </h1>
            <p className="text-base text-[#727873] leading-relaxed max-w-xl">
              CivicLens AI connects residents and municipal engineering departments through documented field photographs, georeferenced complaints, and transparent computer-vision triage.
            </p>

            <div className="flex flex-col sm:flex-row gap-3 pt-1">
              <Link to={user ? "/report" : "/register"} className="w-full sm:w-auto">
                <Button size="lg" className="w-full sm:w-auto">
                  Submit a Civic Report
                  <ArrowRight className="w-4 h-4" />
                </Button>
              </Link>
              <Link to={user ? portalTarget : "/login"} className="w-full sm:w-auto">
                <Button variant="secondary" size="lg" className="w-full sm:w-auto">
                  {user ? "Go to Dashboard" : "Municipal Operations Login"}
                </Button>
              </Link>
            </div>

            <div className="pt-4 border-t border-[#E5E5DF] grid grid-cols-3 gap-4 text-xs">
              <div>
                <span className="text-[#727873] block">Active Models</span>
                <span className="font-semibold text-[#202A27] text-sm tabular-nums mt-0.5 block">
                  {stats ? `${stats.loaded_models.length} YOLOv11n` : "YOLOv11n"}
                </span>
              </div>
              <div>
                <span className="text-[#727873] block">Geotagging</span>
                <span className="font-semibold text-[#202A27] text-sm mt-0.5 block">
                  OpenStreetMap
                </span>
              </div>
              <div>
                <span className="text-[#727873] block">Severity Engine</span>
                <span className="font-semibold text-[#202A27] text-sm mt-0.5 block">
                  4-Tier Priority
                </span>
              </div>
            </div>
          </div>

          <div className="lg:col-span-6">
            <div className="bg-[#FFFFFF] border border-[#E5E5DF] rounded-lg p-2">
              <img
                src="/images/hero-infrastructure.jpg"
                alt="Clean municipal boulevard with asphalt pavement, storm drain, and pedestrian curb"
                className="w-full h-64 sm:h-80 lg:h-[380px] object-cover rounded"
              />
              <div className="px-2 pt-2.5 pb-1 flex flex-wrap items-center justify-between gap-2 text-xs text-[#727873]">
                <span>Road surface, storm-drainage, and corridor asset monitoring</span>
                <span className="font-medium text-[#53665A]">Field Evidence Standard</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Live Backend Telemetry Band */}
      <section id="telemetry" className="border-y border-[#E5E5DF] bg-[#FFFFFF]">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-2 mb-5">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.12em] text-[#53665A]">
                Live Registry Metrics
              </p>
              <h2 className="font-display font-semibold text-xl text-[#202A27] mt-0.5">
                Recorded Platform Activity
              </h2>
            </div>
            <span className="text-xs text-[#727873]">
              Sourced directly from MongoDB & active model registry
            </span>
          </div>

          {!stats && !statsError ? (
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              <Skeleton className="h-20" />
              <Skeleton className="h-20" />
              <Skeleton className="h-20" />
              <Skeleton className="h-20" />
            </div>
          ) : statsError || !stats ? (
            <div className="bg-[#F6F5F0] border border-[#E5E5DF] rounded-md px-4 py-3 text-sm text-[#727873]">
              Backend telemetry endpoint is currently unreachable. Start the FastAPI service to display live counts.
            </div>
          ) : (
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="bg-[#F6F5F0] border border-[#E5E5DF] rounded-md p-4">
                <span className="text-xs text-[#727873]">Logged Complaints</span>
                <p className="font-display font-bold text-2xl text-[#202A27] tabular-nums mt-1">
                  {stats.total_complaints}
                </p>
              </div>
              <div className="bg-[#F6F5F0] border border-[#E5E5DF] rounded-md p-4">
                <span className="text-xs text-[#727873]">In Progress</span>
                <p className="font-display font-bold text-2xl text-[#53665A] tabular-nums mt-1">
                  {stats.in_progress_count}
                </p>
              </div>
              <div className="bg-[#F6F5F0] border border-[#E5E5DF] rounded-md p-4">
                <span className="text-xs text-[#727873]">Resolved Cases</span>
                <p className="font-display font-bold text-2xl text-[#477B5C] tabular-nums mt-1">
                  {stats.resolved_count}
                </p>
              </div>
              <div className="bg-[#F6F5F0] border border-[#E5E5DF] rounded-md p-4">
                <span className="text-xs text-[#727873]">AI Image Scans</span>
                <p className="font-display font-bold text-2xl text-[#202A27] tabular-nums mt-1">
                  {stats.total_ai_predictions}
                </p>
              </div>
            </div>
          )}
        </div>
      </section>

      {/* How the Platform Works */}
      <section id="workflow" className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
        <div className="max-w-2xl mb-8">
          <p className="text-xs font-semibold uppercase tracking-[0.12em] text-[#53665A]">
            Operational Workflow
          </p>
          <h2 className="font-display font-bold text-2xl sm:text-3xl text-[#202A27] mt-1">
            From street-level photograph to dispatched municipal crew.
          </h2>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            {
              step: "01",
              title: "Capture & Geotag",
              desc: "Upload a field photograph or take a live camera shot with GPS coordinates or map placement.",
              icon: <MapPin className="w-4 h-4 text-[#53665A]" />,
            },
            {
              step: "02",
              title: "Visual Classification",
              desc: "Trained YOLOv11n detectors highlight surface defects, waste piles, or water leakage with bounding boxes.",
              icon: <ScanSearch className="w-4 h-4 text-[#53665A]" />,
            },
            {
              step: "03",
              title: "Human Confirmation",
              desc: "Residents confirm the final category alongside transparent AI suggestions and severity scoring.",
              icon: <ClipboardCheck className="w-4 h-4 text-[#53665A]" />,
            },
            {
              step: "04",
              title: "Audit & Resolution",
              desc: "Municipal admins filter queues, dispatch field teams, record notes, and notify reporters in real time.",
              icon: <CheckCircle2 className="w-4 h-4 text-[#477B5C]" />,
            },
          ].map((item) => (
            <SurfaceCard key={item.step} className="p-5 flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs font-semibold tabular-nums text-[#D9A441]">
                    STEP {item.step}
                  </span>
                  {item.icon}
                </div>
                <h3 className="font-display font-semibold text-base text-[#202A27]">
                  {item.title}
                </h3>
                <p className="text-sm text-[#727873] mt-2 leading-relaxed">{item.desc}</p>
              </div>
            </SurfaceCard>
          ))}
        </div>
      </section>

      {/* Issue Categories */}
      <section id="categories" className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 pb-14">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
          <div className="lg:col-span-5">
            <div className="bg-[#FFFFFF] border border-[#E5E5DF] rounded-lg p-2">
              <img
                src="/images/civic-field.jpg"
                alt="Municipal road edge, concrete stormwater drain, and civic sanitation containers"
                className="w-full h-64 sm:h-72 object-cover rounded"
              />
              <div className="px-2 pt-2.5 pb-1 text-xs text-[#727873]">
                Dedicated single-task detection models prevent cross-domain label confusion.
              </div>
            </div>
          </div>

          <div className="lg:col-span-7 space-y-4">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.12em] text-[#53665A]">
                Supported Civic Domains
              </p>
              <h2 className="font-display font-bold text-2xl text-[#202A27] mt-1">
                Focused inspection across critical urban infrastructure
              </h2>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {[
                {
                  title: "Road Damage & Potholes",
                  detail:
                    "Detects longitudinal cracks (D00), transverse cracks (D10), alligator cracking (D20), and potholes (D40).",
                  count: stats?.category_counts?.road_damage,
                },
                {
                  title: "Solid Waste & Garbage",
                  detail:
                    "Identifies 10 litter and municipal waste categories including plastic accumulation, cans, paper, and glass.",
                  count: stats?.category_counts?.garbage,
                },
                {
                  title: "Water Leakage",
                  detail:
                    "Detects active pipe leaks, surface water pooling, and damaged supply mains for rapid dispatch.",
                  count: stats?.category_counts?.water_leakage,
                },
                {
                  title: "Street Infrastructure & Other",
                  detail:
                    "Covers drainage grates, signage, streetlights, and general civic hazards routed directly to ward engineers.",
                  count:
                    stats !== null
                      ? (stats.category_counts?.street_infrastructure || 0) +
                        (stats.category_counts?.other || 0)
                      : undefined,
                },
              ].map((cat) => (
                <SurfaceCard key={cat.title} className="p-4">
                  <div className="flex items-start justify-between gap-2">
                    <h3 className="font-display font-semibold text-sm text-[#202A27]">
                      {cat.title}
                    </h3>
                    {cat.count !== undefined && (
                      <span className="text-xs tabular-nums text-[#727873] shrink-0">
                        {cat.count} logged
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-[#727873] mt-2 leading-relaxed">{cat.detail}</p>
                </SurfaceCard>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* AI Verification & Tracking Transparency */}
      <section id="ai-detection" className="border-t border-[#E5E5DF] bg-[#FFFFFF]">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <SurfaceCard className="p-6 bg-[#F6F5F0]">
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.1em] text-[#53665A]">
                <Layers className="w-4 h-4" />
                AI Detection Methodology
              </div>
              <h3 className="font-display font-semibold text-lg text-[#202A27] mt-2">
                Separate specialist models, never fabricated predictions
              </h3>
              <p className="text-sm text-[#727873] mt-2 leading-relaxed">
                Each uploaded photograph runs through isolated YOLOv11n task weights (`pothole`, `garbage`, `water_leakage`). Bounding boxes, confidence percentages, and skipped tasks are logged verbatim to MongoDB — if no defect crosses threshold, none is claimed.
              </p>
            </SurfaceCard>

            <SurfaceCard className="p-6 bg-[#F6F5F0]">
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.1em] text-[#53665A]">
                <ShieldCheck className="w-4 h-4" />
                Accountable Status Tracking
              </div>
              <h3 className="font-display font-semibold text-lg text-[#202A27] mt-2">
                Clear citizen visibility from intake to field resolution
              </h3>
              <p className="text-sm text-[#727873] mt-2 leading-relaxed">
                Every complaint carries a transparent 4-tier severity score (`Low`, `Medium`, `High`, `Critical`), timestamped status history (`Pending → In Progress → Resolved`), municipal resolution remarks, and automatic citizen alerts.
              </p>
            </SurfaceCard>
          </div>
        </div>
      </section>

      {/* Call to Action */}
      <section className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
        <div className="bg-[#53665A] text-white rounded-lg p-6 sm:p-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="max-w-xl">
            <h2 className="font-display font-bold text-2xl">
              Document civic maintenance issues with verifiable evidence.
            </h2>
            <p className="text-sm text-white/80 mt-2">
              Register as a resident to submit geotagged complaints or sign in as a municipal engineer to manage active ward queues.
            </p>
          </div>
          <div className="flex flex-col sm:flex-row gap-3 shrink-0">
            <Link to={user ? "/report" : "/register"}>
              <Button className="w-full sm:w-auto bg-[#FFFFFF] text-[#202A27] hover:bg-[#F6F5F0]">
                {user ? "New Complaint" : "Get Started"}
              </Button>
            </Link>
            <Link to="/login">
              <Button
                variant="secondary"
                className="w-full sm:w-auto bg-transparent text-white border-white/30 hover:bg-white/10"
              >
                Sign In
              </Button>
            </Link>
          </div>
        </div>
      </section>

      {/* Professional Footer */}
      <footer className="border-t border-[#E5E5DF] bg-[#FFFFFF]">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 text-xs text-[#727873]">
          <CivicLogo />
          <div className="flex flex-wrap items-center gap-5">
            <Link to="/login" className="hover:text-[#202A27]">
              Portal Login
            </Link>
            <Link to="/register" className="hover:text-[#202A27]">
              Citizen Registration
            </Link>
            <a href="/docs" className="hover:text-[#202A27]">
              REST API Docs
            </a>
          </div>
          <p>CivicLens AI · FastAPI, MongoDB, YOLOv11n & OpenStreetMap</p>
        </div>
      </footer>
    </div>
  );
}
