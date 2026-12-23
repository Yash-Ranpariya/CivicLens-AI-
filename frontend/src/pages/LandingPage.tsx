import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Camera,
  CheckCircle2,
  ClipboardCheck,
  Menu,
  Pause,
  Play,
  ScanSearch,
  ShieldCheck,
  UserCheck,
  X,
} from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import type { PublicStatsResponse } from "../types/api";
import { Button, CivicLogo, Skeleton } from "../components/ui/Primitives";
import { HeroMotionBackdrop } from "../components/ui/HeroMotionBackdrop";
import { PageIntroOverlay } from "../components/ui/PageIntroOverlay";

interface AiShowcaseSample {
  id: "road_damage" | "garbage";
  tabLabel: string;
  imageUrl: string;
  imageWidth: number;
  imageHeight: number;
  detectedCategory: string;
  modelName: string;
  topConfidence: string;
  humanStatus: string;
  sourceLabel: string;
  boxes: Array<{
    label: string;
    confidence: string;
    color: string;
    xyxy: [number, number, number, number];
  }>;
}

// Exact inference outputs recorded from CivicLensPredictor on workspace/Wikimedia field photos
const AI_SHOWCASE_SAMPLES: AiShowcaseSample[] = [
  {
    id: "road_damage",
    tabLabel: "Road Damage Example",
    imageUrl: "/images/ai-verification-sample.jpg",
    imageWidth: 720,
    imageHeight: 720,
    detectedCategory: "Road Damage",
    modelName: "YOLOv11n · models/pothole/best.pt",
    topConfidence: "56.6%",
    humanStatus: "Confirmed by Resident",
    sourceLabel: "RDD2022 India Test Sample (India_India_000043.jpg)",
    boxes: [
      {
        label: "Pothole (D40)",
        confidence: "56.6%",
        color: "#53665A",
        xyxy: [322.92, 497.11, 476.61, 540.92],
      },
      {
        label: "Alligator Crack (D20)",
        confidence: "50.6%",
        color: "#D9A441",
        xyxy: [12.99, 500.21, 713.82, 664.16],
      },
      {
        label: "Pothole (D40)",
        confidence: "26.7%",
        color: "#53665A",
        xyxy: [209.81, 493.48, 269.48, 525.11],
      },
    ],
  },
  {
    id: "garbage",
    tabLabel: "Solid Waste Example",
    imageUrl: "/images/cat-garbage.jpg",
    imageWidth: 1280,
    imageHeight: 960,
    detectedCategory: "Solid Waste & Garbage",
    modelName: "YOLOv11n · models/garbage/best.pt",
    topConfidence: "61.1%",
    humanStatus: "Confirmed by Municipal Inspector",
    sourceLabel: "Street Commercial Waste Inspection",
    boxes: [
      {
        label: "Paper / Cardboard",
        confidence: "61.1%",
        color: "#C28A32",
        xyxy: [582.72, 687.22, 827.88, 858.84],
      },
      {
        label: "Paper / Cardboard",
        confidence: "47.1%",
        color: "#C28A32",
        xyxy: [740.56, 293.1, 905.5, 411.73],
      },
      {
        label: "Paper / Cardboard",
        confidence: "39.7%",
        color: "#C28A32",
        xyxy: [805.68, 710.07, 1036.6, 855.98],
      },
    ],
  },
];

export function LandingPage() {
  const { user } = useAuth();
  const [stats, setStats] = useState<PublicStatsResponse | null>(null);
  const [statsError, setStatsError] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [activeSampleId, setActiveSampleId] = useState<"road_damage" | "garbage">("road_damage");
  const [introKey, setIntroKey] = useState(0);
  const [videoPlaying, setVideoPlaying] = useState(true);
  const videoRef = useRef<HTMLVideoElement | null>(null);

  useEffect(() => {
    const reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    if (reduced && videoRef.current) {
      videoRef.current.pause();
      setVideoPlaying(false);
    }
  }, []);

  const toggleVideoPlayback = () => {
    const v = videoRef.current;
    if (!v) return;
    if (v.paused) {
      void v.play();
      setVideoPlaying(true);
    } else {
      v.pause();
      setVideoPlaying(false);
    }
  };

  const replayIntro = () => {
    sessionStorage.removeItem("civiclens_intro_played_v1");
    setIntroKey((k) => k + 1);
  };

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
  const activeSample =
    AI_SHOWCASE_SAMPLES.find((s) => s.id === activeSampleId) || AI_SHOWCASE_SAMPLES[0];

  const totalCount = stats?.total_complaints ?? 0;
  const pendingShare = totalCount > 0 && stats ? Math.round((stats.pending_count / totalCount) * 100) : 0;
  const activeShare =
    totalCount > 0 && stats ? Math.round((stats.in_progress_count / totalCount) * 100) : 0;
  const resolvedShare =
    totalCount > 0 && stats ? Math.round((stats.resolved_count / totalCount) * 100) : 0;

  return (
    <div className="min-h-screen bg-[#F6F5F0] text-[#202A27]">
      <PageIntroOverlay key={introKey} />

      {/* Minimal Navigation Bar */}
      <header className="sticky top-0 z-30 bg-[#F6F5F0]/95 backdrop-blur-sm border-b border-[#E5E5DF]">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
          <Link to="/" className="focus:outline-none">
            <CivicLogo />
          </Link>

          <nav
            aria-label="Landing Navigation"
            className="hidden md:flex items-center gap-7 text-sm text-[#727873]"
          >
            <a href="#telemetry" className="hover:text-[#202A27] transition-colors">
              Metrics
            </a>
            <a href="#workflow" className="hover:text-[#202A27] transition-colors">
              How It Works
            </a>
            <a href="#ai-verification" className="hover:text-[#202A27] transition-colors">
              AI Verification
            </a>
            <a href="#categories" className="hover:text-[#202A27] transition-colors">
              Categories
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
              href="#telemetry"
              onClick={() => setMobileMenuOpen(false)}
              className="block py-2 text-sm font-medium text-[#202A27]"
            >
              Live Platform Metrics
            </a>
            <a
              href="#workflow"
              onClick={() => setMobileMenuOpen(false)}
              className="block py-2 text-sm font-medium text-[#202A27]"
            >
              How It Works
            </a>
            <a
              href="#ai-verification"
              onClick={() => setMobileMenuOpen(false)}
              className="block py-2 text-sm font-medium text-[#202A27]"
            >
              AI Verification
            </a>
            <a
              href="#categories"
              onClick={() => setMobileMenuOpen(false)}
              className="block py-2 text-sm font-medium text-[#202A27]"
            >
              Categories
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
                    <Button className="w-full">Report an Issue</Button>
                  </Link>
                </>
              )}
            </div>
          </div>
        )}
      </header>

      {/* 1. Refined Editorial Hero Section with Topographic Motion Backdrop & YOLOv11n Reel */}
      <section className="relative overflow-hidden">
        <HeroMotionBackdrop />
        <div className="relative z-10 max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 pt-8 pb-12 sm:pt-12 sm:pb-16">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-12 items-center">
            <div className="lg:col-span-6 space-y-5">
              <div className="flex flex-wrap items-center gap-2.5 hero-stagger-1">
                <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.14em] text-[#53665A]">
                  <span className="w-2 h-2 rounded-full bg-[#477B5C] animate-pulse" />
                  Municipal Infrastructure Reporting & Triage
                </span>
              </div>
              <h1 className="font-display font-bold text-3xl sm:text-4xl lg:text-[42px] leading-[1.14] text-[#202A27] hero-stagger-1">
                Report damaged roads, waste overflow, and water leaks with visual proof.
              </h1>
              <p className="text-base text-[#727873] leading-relaxed max-w-xl hero-stagger-2">
                CivicLens AI connects residents and municipal engineering teams through geotagged street photographs, automated YOLOv11n defect verification, and transparent status tracking.
              </p>

              <div className="flex flex-col sm:flex-row gap-3 pt-1 hero-stagger-2">
                <Link to={user ? "/report" : "/register"} className="w-full sm:w-auto">
                  <Button size="lg" className="w-full sm:w-auto">
                    Submit a Civic Report
                    <ArrowRight className="w-4 h-4" />
                  </Button>
                </Link>
                <Link to={user ? portalTarget : "/login"} className="w-full sm:w-auto">
                  <Button variant="secondary" size="lg" className="w-full sm:w-auto">
                    {user ? "Open Dashboard" : "Municipal Sign In"}
                  </Button>
                </Link>
              </div>

              <div className="pt-4 border-t border-[#E5E5DF] grid grid-cols-3 gap-4 text-xs hero-stagger-3">
                <div>
                  <span className="text-[#727873] block">Vision Engine</span>
                  <span className="font-semibold text-[#202A27] text-sm tabular-nums mt-0.5 block">
                    {stats ? `${stats.loaded_models.length} YOLOv11n` : "3 YOLOv11n"}
                  </span>
                </div>
                <div>
                  <span className="text-[#727873] block">Mapping</span>
                  <span className="font-semibold text-[#202A27] text-sm mt-0.5 block">
                    OpenStreetMap
                  </span>
                </div>
                <div>
                  <span className="text-[#727873] block">Triage SLA</span>
                  <span className="font-semibold text-[#202A27] text-sm mt-0.5 block">
                    4-Tier Severity
                  </span>
                </div>
              </div>
            </div>

            <div className="lg:col-span-6 hero-stagger-4">
              <figure className="bg-[#FFFFFF] border border-[#E5E5DF] rounded-lg p-2 shadow-sm">
                <div className="relative rounded overflow-hidden bg-[#202A27]">
                  <video
                    ref={videoRef}
                    src="/videos/civiclens-hero-reel.mp4"
                    poster="/images/hero-civic-damage.jpg"
                    autoPlay
                    loop
                    muted
                    playsInline
                    className="w-full aspect-[4/3] object-cover block"
                    aria-label="CivicLens AI multi-issue YOLOv11n detection showcase video"
                  />
                </div>
                <figcaption className="px-2 pt-2.5 pb-1 flex flex-wrap items-center justify-between gap-2 text-xs text-[#727873]">
                  <span>Automated scan across road damage, waste & water pooling</span>
                  <div className="inline-flex items-center gap-3">
                    <button
                      type="button"
                      onClick={toggleVideoPlayback}
                      aria-label={videoPlaying ? "Pause showcase video" : "Play showcase video"}
                      className="font-medium text-[#202A27] hover:text-[#53665A] inline-flex items-center gap-1"
                    >
                      {videoPlaying ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
                      <span>{videoPlaying ? "Pause" : "Play"}</span>
                    </button>
                    <button
                      type="button"
                      onClick={replayIntro}
                      className="font-medium text-[#53665A] hover:underline"
                    >
                      Replay Intro
                    </button>
                  </div>
                </figcaption>
              </figure>
            </div>
          </div>
        </div>
      </section>

      {/* 2. Live Platform Metrics (Actual Backend Counts + Restrained Visualization) */}
      <section id="telemetry" className="border-y border-[#E5E5DF] bg-[#FFFFFF]">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-9">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-2 mb-6">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.12em] text-[#53665A]">
                Live Platform Metrics
              </p>
              <h2 className="font-display font-semibold text-xl sm:text-2xl text-[#202A27] mt-0.5">
                Current Municipal Registry Status
              </h2>
            </div>
            <span className="text-xs text-[#727873]">
              Live query from MongoDB & active model registry
            </span>
          </div>

          {!stats && !statsError ? (
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              <Skeleton className="h-24" />
              <Skeleton className="h-24" />
              <Skeleton className="h-24" />
              <Skeleton className="h-24" />
            </div>
          ) : statsError || !stats ? (
            <div className="bg-[#F6F5F0] border border-[#E5E5DF] rounded-md px-4 py-3 text-sm text-[#727873]">
              Live backend metrics unavailable. Ensure FastAPI (`/api/public/stats`) is running.
            </div>
          ) : (
            <div className="space-y-4">
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
                <div className="bg-[#F6F5F0] border border-[#E5E5DF] rounded-md p-4">
                  <span className="text-xs text-[#727873] block">Total Complaints</span>
                  <p className="font-display font-bold text-2xl sm:text-3xl text-[#202A27] tabular-nums mt-1">
                    {stats.total_complaints}
                  </p>
                  <span className="text-[11px] text-[#727873] mt-1 block">
                    All logged civic records
                  </span>
                </div>

                <div className="bg-[#F6F5F0] border border-[#E5E5DF] rounded-md p-4">
                  <span className="text-xs text-[#727873] block">Pending Complaints</span>
                  <p className="font-display font-bold text-2xl sm:text-3xl text-[#C28A32] tabular-nums mt-1">
                    {stats.pending_count}
                  </p>
                  <span className="text-[11px] text-[#727873] tabular-nums mt-1 block">
                    {pendingShare}% of total volume
                  </span>
                </div>

                <div className="bg-[#F6F5F0] border border-[#E5E5DF] rounded-md p-4">
                  <span className="text-xs text-[#727873] block">Resolved Complaints</span>
                  <p className="font-display font-bold text-2xl sm:text-3xl text-[#477B5C] tabular-nums mt-1">
                    {stats.resolved_count}
                  </p>
                  <span className="text-[11px] text-[#727873] tabular-nums mt-1 block">
                    {resolvedShare}% resolution rate
                  </span>
                </div>

                <div className="bg-[#F6F5F0] border border-[#E5E5DF] rounded-md p-4">
                  <span className="text-xs text-[#727873] block">AI Detections</span>
                  <p className="font-display font-bold text-2xl sm:text-3xl text-[#53665A] tabular-nums mt-1">
                    {stats.total_ai_predictions}
                  </p>
                  <span className="text-[11px] text-[#727873] tabular-nums mt-1 block">
                    {stats.loaded_models.length} active vision models
                  </span>
                </div>
              </div>

              {/* Restrained horizontal proportion bar */}
              <div className="bg-[#F6F5F0] border border-[#E5E5DF] rounded-md p-3.5">
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs mb-2">
                  <span className="font-medium text-[#202A27]">Resolution Queue Distribution</span>
                  <div className="flex flex-wrap items-center gap-4 text-[#727873] tabular-nums">
                    <span className="inline-flex items-center gap-1.5">
                      <span className="w-2 h-2 rounded-sm bg-[#C28A32]" />
                      Pending ({stats.pending_count})
                    </span>
                    <span className="inline-flex items-center gap-1.5">
                      <span className="w-2 h-2 rounded-sm bg-[#53665A]" />
                      In Progress ({stats.in_progress_count})
                    </span>
                    <span className="inline-flex items-center gap-1.5">
                      <span className="w-2 h-2 rounded-sm bg-[#477B5C]" />
                      Resolved ({stats.resolved_count})
                    </span>
                  </div>
                </div>
                <div className="h-2.5 w-full bg-[#E5E5DF] rounded overflow-hidden flex">
                  {totalCount > 0 && (
                    <>
                      <div
                        className="bg-[#C28A32] h-full"
                        style={{ width: `${pendingShare}%` }}
                      />
                      <div
                        className="bg-[#53665A] h-full"
                        style={{ width: `${activeShare}%` }}
                      />
                      <div
                        className="bg-[#477B5C] h-full"
                        style={{ width: `${resolvedShare}%` }}
                      />
                    </>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      </section>

      {/* 3. How It Works (Clean 4-Step Editorial Strip) */}
      <section id="workflow" className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
        <div className="max-w-2xl mb-8">
          <p className="text-xs font-semibold uppercase tracking-[0.12em] text-[#53665A]">
            How It Works
          </p>
          <h2 className="font-display font-bold text-2xl sm:text-3xl text-[#202A27] mt-1">
            Structured accountability from resident photo to resolved work order.
          </h2>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 border border-[#E5E5DF] rounded-lg bg-[#FFFFFF] divide-y sm:divide-y-0 sm:divide-x divide-[#E5E5DF] overflow-hidden">
          {[
            {
              step: "01",
              title: "Citizen reports an issue",
              desc: "Upload a field photograph with optional GPS coordinates and confirm the issue category.",
              icon: <Camera className="w-4 h-4 text-[#53665A]" />,
            },
            {
              step: "02",
              title: "AI analyzes the uploaded image",
              desc: "Trained YOLOv11n models scan for surface damage, waste, or water leaks and record confidence scores.",
              icon: <ScanSearch className="w-4 h-4 text-[#53665A]" />,
            },
            {
              step: "03",
              title: "Municipal team reviews the complaint",
              desc: "Engineers filter ward queues by priority, verify annotated evidence, and assign field crews.",
              icon: <ShieldCheck className="w-4 h-4 text-[#53665A]" />,
            },
            {
              step: "04",
              title: "Issue resolution is tracked",
              desc: "Status updates from Pending to Resolved notify the reporting resident with closure remarks.",
              icon: <CheckCircle2 className="w-4 h-4 text-[#477B5C]" />,
            },
          ].map((item) => (
            <div key={item.step} className="p-5 sm:p-6 flex flex-col justify-between gap-4">
              <div>
                <div className="flex items-center justify-between mb-4">
                  <span className="text-xs font-semibold tabular-nums tracking-wider text-[#D9A441]">
                    STEP {item.step}
                  </span>
                  <div className="w-8 h-8 rounded-md bg-[#F6F5F0] border border-[#E5E5DF] flex items-center justify-center">
                    {item.icon}
                  </div>
                </div>
                <h3 className="font-display font-semibold text-base text-[#202A27]">
                  {item.title}
                </h3>
                <p className="text-xs sm:text-sm text-[#727873] mt-2 leading-relaxed">
                  {item.desc}
                </p>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* 4. AI Verification Section (Real Recorded Detection Output + Original Side-by-Side) */}
      <section id="ai-verification" className="border-y border-[#E5E5DF] bg-[#FFFFFF]">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-7">
            <div className="max-w-2xl">
              <p className="text-xs font-semibold uppercase tracking-[0.12em] text-[#53665A]">
                AI Verification
              </p>
              <h2 className="font-display font-bold text-2xl sm:text-3xl text-[#202A27] mt-1">
                Verifiable bounding-box output paired with human confirmation.
              </h2>
              <p className="text-sm text-[#727873] mt-1.5">
                Every automated scan preserves the raw original photograph alongside exact model coordinates and explicit human verification status.
              </p>
            </div>

            <div className="inline-flex rounded-md border border-[#E5E5DF] bg-[#F6F5F0] p-0.5 self-start">
              {AI_SHOWCASE_SAMPLES.map((s) => (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => setActiveSampleId(s.id)}
                  className={`px-3 py-2 text-xs font-medium rounded min-h-[40px] transition-colors ${
                    activeSampleId === s.id
                      ? "bg-[#FFFFFF] text-[#202A27] border border-[#E5E5DF]"
                      : "text-[#727873] hover:text-[#202A27]"
                  }`}
                >
                  {s.tabLabel}
                </button>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            {/* Side-by-side Original vs Bounding-Box Output */}
            <div className="lg:col-span-8 grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <div className="flex items-center justify-between text-xs text-[#727873]">
                  <span className="font-medium text-[#202A27]">Original Uploaded Image</span>
                  <span>Unmodified Evidence</span>
                </div>
                <div className="rounded-md border border-[#E5E5DF] bg-[#F6F5F0] overflow-hidden">
                  <img
                    src={activeSample.imageUrl}
                    alt={`Original upload for ${activeSample.detectedCategory}`}
                    className="w-full aspect-[4/3] object-cover block"
                  />
                </div>
              </div>

              <div className="space-y-1.5">
                <div className="flex items-center justify-between text-xs text-[#727873]">
                  <span className="font-medium text-[#202A27]">AI Bounding-Box Detection</span>
                  <span className="tabular-nums">{activeSample.boxes.length} detections</span>
                </div>
                <div className="relative rounded-md border border-[#E5E5DF] bg-[#F6F5F0] overflow-hidden aspect-[4/3]">
                  <img
                    src={activeSample.imageUrl}
                    alt={`Annotated AI detection for ${activeSample.detectedCategory}`}
                    className="w-full h-full object-cover block"
                  />
                  <svg
                    viewBox={`0 0 ${activeSample.imageWidth} ${activeSample.imageHeight}`}
                    preserveAspectRatio="xMidYMid slice"
                    className="absolute inset-0 w-full h-full pointer-events-none"
                    aria-label="Actual model bounding boxes"
                  >
                    {activeSample.boxes.map((box, i) => {
                      const [x1, y1, x2, y2] = box.xyxy;
                      const bw = Math.max(4, x2 - x1);
                      const bh = Math.max(4, y2 - y1);
                      const labelText = `${box.label} ${box.confidence}`;
                      const fontSize = Math.round(activeSample.imageWidth * 0.022);
                      const tagH = Math.round(fontSize * 1.65);
                      const tagW = Math.min(
                        activeSample.imageWidth - x1 - 4,
                        Math.round(labelText.length * fontSize * 0.58 + 12)
                      );
                      // Place wide/outer region tags near bottom edge if they would collide horizontally near top edge
                      const placeBottom = i === 1 && activeSample.id === "road_damage";
                      const tagX =
                        i === 2 && activeSample.id === "road_damage"
                          ? Math.max(4, Math.round(x2 - tagW))
                          : x1;
                      const tagY = placeBottom
                        ? Math.min(activeSample.imageHeight - tagH - 4, y2 - tagH - 2)
                        : y1 > tagH + 4
                        ? y1 - tagH
                        : y1 + 2;
                      return (
                        <g key={`${box.label}-${i}`}>
                          <rect
                            x={x1}
                            y={y1}
                            width={bw}
                            height={bh}
                            fill={`${box.color}20`}
                            stroke={box.color}
                            strokeWidth={Math.max(3, activeSample.imageWidth * 0.005)}
                          />
                          <rect x={tagX} y={tagY} width={tagW} height={tagH} fill={box.color} rx={3} />
                          <text
                            x={tagX + 6}
                            y={tagY + fontSize + 2}
                            fill="#FFFFFF"
                            fontSize={fontSize}
                            fontWeight="600"
                            fontFamily="Inter, sans-serif"
                          >
                            {labelText}
                          </text>
                        </g>
                      );
                    })}
                  </svg>
                </div>
              </div>
            </div>

            {/* Technical Metadata Panel */}
            <div className="lg:col-span-4 bg-[#F6F5F0] border border-[#E5E5DF] rounded-lg p-5 space-y-4">
              <div className="pb-3 border-b border-[#E5E5DF]">
                <span className="text-[11px] uppercase tracking-wider text-[#727873] font-semibold block">
                  Verified Inference Record
                </span>
                <p className="text-xs text-[#727873] mt-0.5">{activeSample.sourceLabel}</p>
              </div>

              <dl className="space-y-3 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <dt className="text-[#727873]">Detected Category</dt>
                  <dd className="font-semibold text-[#202A27]">{activeSample.detectedCategory}</dd>
                </div>
                <div className="flex items-center justify-between gap-2">
                  <dt className="text-[#727873]">Top Confidence Score</dt>
                  <dd className="font-semibold text-[#53665A] tabular-nums">
                    {activeSample.topConfidence}
                  </dd>
                </div>
                <div className="flex items-center justify-between gap-2">
                  <dt className="text-[#727873]">Human Verification</dt>
                  <dd className="inline-flex items-center gap-1 font-semibold text-[#477B5C]">
                    <UserCheck className="w-3.5 h-3.5" />
                    {activeSample.humanStatus}
                  </dd>
                </div>
                <div className="flex items-center justify-between gap-2">
                  <dt className="text-[#727873]">Model Weights</dt>
                  <dd className="font-medium text-[#202A27] text-right">{activeSample.modelName}</dd>
                </div>
              </dl>

              <div className="pt-3 border-t border-[#E5E5DF] space-y-1.5">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-[#727873] block">
                  Detected Regions
                </span>
                {activeSample.boxes.map((b, idx) => (
                  <div
                    key={`${b.label}-${idx}`}
                    className="bg-[#FFFFFF] border border-[#E5E5DF] rounded px-3 py-1.5 flex items-center justify-between text-xs"
                  >
                    <span className="text-[#202A27] font-medium">{b.label}</span>
                    <span className="tabular-nums font-semibold text-[#53665A]">
                      {b.confidence}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 5. Category Section (Authentic Photographs for Road Damage, Garbage, Water Leakage) */}
      <section id="categories" className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
        <div className="max-w-2xl mb-8">
          <p className="text-xs font-semibold uppercase tracking-[0.12em] text-[#53665A]">
            Inspection Domains
          </p>
          <h2 className="font-display font-bold text-2xl sm:text-3xl text-[#202A27] mt-1">
            Three specialist detection models built for real civic hazards.
          </h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {[
            {
              title: "Road Damage",
              image: "/images/cat-road-damage.jpg",
              alt: "Asphalt street pothole holding rainwater on municipal pavement",
              classes: "D00 Longitudinal · D10 Transverse · D20 Alligator · D40 Pothole",
              desc: "Trained on the 6-country RDD2022 benchmark to pinpoint potholes and pavement cracks across urban roadways.",
              count: stats?.category_counts?.road_damage,
            },
            {
              title: "Garbage",
              image: "/images/cat-garbage.jpg",
              alt: "Overflowing commercial waste bins and scattered cardboard boxes on city sidewalk",
              classes: "10 Solid Waste & Litter Classes",
              desc: "Detects uncollected roadside waste, cardboard accumulation, plastic wrappers, bottles, cans, and dumped debris.",
              count: stats?.category_counts?.garbage,
            },
            {
              title: "Water Leakage",
              image: "/images/cat-water-leakage.jpg",
              alt: "Street-level municipal water main break flooding roadway surface",
              classes: "Pipe Leakage & Surface Pooling",
              desc: "Identifies active supply-line bursts, valve seepage, and standing water hazards so utility crews dispatch rapidly.",
              count: stats?.category_counts?.water_leakage,
            },
          ].map((cat) => (
            <article
              key={cat.title}
              className="bg-[#FFFFFF] border border-[#E5E5DF] rounded-lg overflow-hidden flex flex-col"
            >
              <div className="aspect-[16/10] bg-[#EFECE4] overflow-hidden">
                <img
                  src={cat.image}
                  alt={cat.alt}
                  className="w-full h-full object-cover block"
                />
              </div>
              <div className="p-5 flex-1 flex flex-col justify-between gap-3">
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="font-display font-semibold text-lg text-[#202A27]">
                      {cat.title}
                    </h3>
                    {cat.count !== undefined && (
                      <span className="text-xs font-medium tabular-nums text-[#53665A] bg-[#F6F5F0] border border-[#E5E5DF] px-2 py-0.5 rounded">
                        {cat.count} logged
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-[#727873] mt-2 leading-relaxed">{cat.desc}</p>
                </div>
                <p className="text-[11px] font-medium text-[#53665A] pt-3 border-t border-[#E5E5DF]">
                  {cat.classes}
                </p>
              </div>
            </article>
          ))}
        </div>
      </section>

      {/* Call to Action */}
      <section className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 pb-14">
        <div className="bg-[#53665A] text-white rounded-lg p-6 sm:p-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="max-w-xl">
            <h2 className="font-display font-bold text-2xl">
              Submit field evidence or review active ward complaints.
            </h2>
            <p className="text-sm text-white/80 mt-2">
              Access your resident portal to log geotagged infrastructure issues or sign in as a municipal administrator.
            </p>
          </div>
          <div className="flex flex-col sm:flex-row gap-3 shrink-0">
            <Link to={user ? "/report" : "/register"}>
              <Button variant="secondary" className="w-full sm:w-auto border-transparent">
                <ClipboardCheck className="w-4 h-4" />
                {user ? "Report an Issue" : "Get Started"}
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

      {/* Footer */}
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
