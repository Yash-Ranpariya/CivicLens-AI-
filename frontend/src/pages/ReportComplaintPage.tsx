import React, { Suspense, lazy, useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import {
  AlertTriangle,
  Camera,
  CheckCircle2,
  LocateFixed,
  ScanSearch,
  Sparkles,
  Upload,
  X,
} from "lucide-react";
import { api, ApiError } from "../api/client";
import { useToast } from "../context/ToastContext";
import type { AIDetectResponse, ComplaintCategory, NearbyComplaintsResponse } from "../types/api";
import { CATEGORY_LABELS, formatConfidence } from "../lib/format";
import { AppShell } from "../components/layout/AppShell";
import { Button, Skeleton, SurfaceCard } from "../components/ui/Primitives";
import { AnnotatedImageViewer } from "../components/ai/AnnotatedImageViewer";

const ComplaintMap = lazy(() =>
  import("../components/map/ComplaintMap").then((m) => ({ default: m.ComplaintMap }))
);

const USER_CATEGORIES: ComplaintCategory[] = [
  "road_damage",
  "garbage",
  "water_leakage",
  "street_infrastructure",
  "other",
];

export function ReportComplaintPage() {
  const navigate = useNavigate();
  const routeState = useLocation().state as {
    draft?: {
      title?: string;
      description?: string;
      category?: ComplaintCategory;
      address?: string;
    };
  } | null;
  const draft = routeState?.draft;
  const { pushToast } = useToast();

  const [step, setStep] = useState<1 | 2 | 3>(draft ? 2 : 1);
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [dragActive, setDragActive] = useState(false);

  const [aiPreview, setAiPreview] = useState<AIDetectResponse | null>(null);
  const [scanningAi, setScanningAi] = useState(false);

  const [confirmedCategory, setConfirmedCategory] = useState<ComplaintCategory>(
    draft?.category || "road_damage"
  );
  const [title, setTitle] = useState(draft?.title || "");
  const [description, setDescription] = useState(draft?.description || "");

  const [address, setAddress] = useState(draft?.address || "");
  const [ward, setWard] = useState("");
  const [city, setCity] = useState("Pune");
  const [coords, setCoords] = useState<{ lat: number; lng: number } | null>(null);
  const [coordsSource, setCoordsSource] = useState<"gps" | "exif" | "map" | null>(null);
  const [locating, setLocating] = useState(false);
  const [nearby, setNearby] = useState<NearbyComplaintsResponse | null>(null);

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [categoryVerified, setCategoryVerified] = useState(false);

  useEffect(() => {
    if (!coords) {
      setNearby(null);
      return;
    }
    let cancelled = false;
    api
      .listNearbyComplaints({
        latitude: coords.lat,
        longitude: coords.lng,
        category: confirmedCategory,
        radius_km: 0.35,
      })
      .then((res) => {
        if (!cancelled) setNearby(res);
      })
      .catch(() => {
        if (!cancelled) setNearby(null);
      });
    return () => {
      cancelled = true;
    };
  }, [coords, confirmedCategory]);

  const attachFile = (chosen: File | undefined | null) => {
    if (!chosen) return;
    if (!/\.(jpe?g|png|webp)$/i.test(chosen.name)) {
      pushToast({
        kind: "error",
        title: "Unsupported image format",
        message: "Please upload a JPG, PNG, or WEBP photograph.",
      });
      return;
    }
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(chosen);
    setPreviewUrl(URL.createObjectURL(chosen));
    setAiPreview(null);
  };

  const clearFile = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(null);
    setPreviewUrl(null);
    setAiPreview(null);
  };

  const runAiPreview = async () => {
    if (!file) return;
    setScanningAi(true);
    setError(null);
    try {
      const res = await api.detectImage(file);
      setAiPreview(res);
      if (res.exif_gps && !coords) {
        setCoords({ lat: res.exif_gps.latitude, lng: res.exif_gps.longitude });
        setCoordsSource("exif");
      }
      pushToast({
        kind: "info",
        title: "AI inspection complete",
        message: res.detected_category
          ? `Suggested category: ${CATEGORY_LABELS[res.detected_category]} (${res.detection_count} detection(s))${res.exif_gps ? " · EXIF GPS captured" : ""}`
          : "No trained defect classes exceeded confidence threshold.",
      });
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "AI detection failed.";
      pushToast({ kind: "error", title: "AI preview error", message: msg });
    } finally {
      setScanningAi(false);
    }
  };

  const requestGps = () => {
    if (!navigator.geolocation) {
      pushToast({
        kind: "warning",
        title: "Geolocation unavailable",
        message: "Tap the map below to pin your coordinates manually.",
      });
      return;
    }
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setCoords({
          lat: Number(pos.coords.latitude.toFixed(6)),
          lng: Number(pos.coords.longitude.toFixed(6)),
        });
        setCoordsSource("gps");
        setLocating(false);
        pushToast({ kind: "success", title: "GPS coordinates captured" });
      },
      () => {
        setLocating(false);
        pushToast({
          kind: "warning",
          title: "Location permission denied",
          message: "You can click the OpenStreetMap panel to place the pin.",
        });
      },
      { enableHighAccuracy: true, timeout: 10000 }
    );
  };

  const needsExplicitConfirmation = Boolean(
    aiPreview &&
      (aiPreview.needs_human_confirmation ||
        aiPreview.detection_count === 0 ||
        (aiPreview.top_confidence ?? 0) < 0.45)
  );

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (title.trim().length < 3 || description.trim().length < 5) {
      setError("Please provide a descriptive title (min 3 chars) and description (min 5 chars).");
      return;
    }
    if (needsExplicitConfirmation && !categoryVerified) {
      setError(
        "AI confidence is insufficient for automatic categorization. Please confirm your selected category in Step 2 before submitting."
      );
      setStep(2);
      return;
    }

    setSubmitting(true);
    try {
      const created = await api.createComplaint({
        title: title.trim(),
        description: description.trim(),
        category: confirmedCategory,
        location: {
          address: address.trim() || undefined,
          ward: ward.trim() || undefined,
          city: city.trim() || "Pune",
          latitude: coords?.lat ?? undefined,
          longitude: coords?.lng ?? undefined,
        },
      });

      if (file) {
        await api.uploadComplaintImage(created.id, file);
      }

      pushToast({
        kind: "success",
        title: "Complaint submitted",
        message: file
          ? "Report logged with uploaded evidence and AI verification."
          : "Report logged with priority assessment.",
      });
      navigate(`/complaints/${created.id}`);
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "Failed to submit complaint.";
      setError(msg);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AppShell
      title="Report a Civic Issue"
      subtitle="Attach field photography, preview AI detection results, and confirm your complaint location."
    >
      {/* Multi-step Indicator */}
      <div className="mb-6 grid grid-cols-3 gap-2">
        {[
          { num: 1 as const, short: "1. Evidence", full: "1. Evidence & AI Scan" },
          { num: 2 as const, short: "2. Details", full: "2. Category & Details" },
          { num: 3 as const, short: "3. Location", full: "3. Location & Submit" },
        ].map((item) => (
          <button
            key={item.num}
            type="button"
            onClick={() => setStep(item.num)}
            className={`min-h-[44px] px-2.5 sm:px-3 py-2 rounded-md border text-xs font-medium text-center sm:text-left transition-colors ${
              step === item.num
                ? "bg-[#53665A] text-white border-[#53665A]"
                : "bg-[#FFFFFF] text-[#202A27] border-[#E5E5DF] hover:bg-[#EFECE4]"
            }`}
          >
            <span className="sm:hidden">{item.short}</span>
            <span className="hidden sm:inline">{item.full}</span>
          </button>
        ))}
      </div>

      {error && (
        <div
          role="alert"
          className="mb-5 bg-[#F7ECEB] border border-[#E4BEBB] text-[#953B34] rounded-md px-4 py-3 text-sm"
        >
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Step 1: Image Upload + AI Preview */}
        {step === 1 && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            <SurfaceCard className="lg:col-span-5 p-5 space-y-4">
              <div>
                <h2 className="font-display font-semibold text-base text-[#202A27]">
                  Field Photograph
                </h2>
                <p className="text-xs text-[#727873] mt-0.5">
                  Upload JPG, PNG, or WEBP up to 10 MB, or capture directly using a mobile camera.
                </p>
              </div>

              <div
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragActive(true);
                }}
                onDragLeave={() => setDragActive(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  setDragActive(false);
                  attachFile(e.dataTransfer.files?.[0]);
                }}
                className={`border-2 border-dashed rounded-lg p-6 text-center transition-colors ${
                  dragActive
                    ? "border-[#53665A] bg-[#EEF2EF]"
                    : "border-[#D5D5CC] bg-[#F6F5F0]"
                }`}
              >
                <Upload className="w-6 h-6 text-[#53665A] mx-auto mb-2" />
                <p className="text-sm font-medium text-[#202A27]">
                  Drag and drop evidence photo here
                </p>
                <p className="text-xs text-[#727873] mt-1">
                  or choose from device storage / camera
                </p>

                <div className="mt-4 flex flex-col sm:flex-row gap-2 justify-center">
                  <label className="cursor-pointer">
                    <span className="inline-flex items-center justify-center gap-2 min-h-[44px] px-4 rounded-md bg-[#FFFFFF] border border-[#E5E5DF] text-xs font-medium text-[#202A27] hover:bg-[#EFECE4]">
                      <Upload className="w-4 h-4" />
                      Browse Files
                    </span>
                    <input
                      type="file"
                      accept="image/jpeg,image/png,image/webp"
                      className="sr-only"
                      onChange={(e) => attachFile(e.target.files?.[0])}
                    />
                  </label>

                  <label className="cursor-pointer">
                    <span className="inline-flex items-center justify-center gap-2 min-h-[44px] px-4 rounded-md bg-[#53665A] text-xs font-medium text-white hover:bg-[#435349]">
                      <Camera className="w-4 h-4" />
                      Use Camera
                    </span>
                    <input
                      type="file"
                      accept="image/*"
                      capture="environment"
                      className="sr-only"
                      onChange={(e) => attachFile(e.target.files?.[0])}
                    />
                  </label>
                </div>
              </div>

              {file && (
                <div className="bg-[#F6F5F0] border border-[#E5E5DF] rounded-md px-3.5 py-2.5 flex items-center justify-between gap-2 text-xs">
                  <span className="font-medium text-[#202A27] truncate">{file.name}</span>
                  <button
                    type="button"
                    onClick={clearFile}
                    aria-label="Remove selected image"
                    className="text-[#727873] hover:text-[#B94B43] p-1 min-w-[32px] min-h-[32px] inline-flex items-center justify-center"
                  >
                    <X className="w-4 h-4" />
                  </button>
                </div>
              )}

              <div className="flex flex-col sm:flex-row gap-2 pt-2">
                <Button
                  type="button"
                  variant="secondary"
                  disabled={!file}
                  loading={scanningAi}
                  onClick={() => void runAiPreview()}
                  className="w-full sm:flex-1"
                >
                  <ScanSearch className="w-4 h-4" />
                  Run AI Detection Preview
                </Button>
                <Button type="button" onClick={() => setStep(2)} className="w-full sm:w-auto">
                  Continue →
                </Button>
              </div>
            </SurfaceCard>

            <SurfaceCard className="lg:col-span-7 p-5">
              <div className="flex items-center justify-between mb-3">
                <h2 className="font-display font-semibold text-base text-[#202A27]">
                  Preview & Bounding-Box Output
                </h2>
                {aiPreview?.detected_category && (
                  <Button
                    type="button"
                    size="sm"
                    variant="secondary"
                    onClick={() => {
                      if (aiPreview.detected_category) {
                        setConfirmedCategory(aiPreview.detected_category);
                        pushToast({
                          kind: "success",
                          title: "Category updated",
                          message: `Confirmed category set to ${CATEGORY_LABELS[aiPreview.detected_category]}.`,
                        });
                      }
                    }}
                  >
                    <Sparkles className="w-3.5 h-3.5 text-[#D9A441]" />
                    Apply AI Category ({CATEGORY_LABELS[aiPreview.detected_category]})
                  </Button>
                )}
              </div>

              <AnnotatedImageViewer imageUrl={previewUrl} result={aiPreview} />
            </SurfaceCard>
          </div>
        )}

        {/* Step 2: Category & Description (Distinguishing AI vs User Confirmed) */}
        {step === 2 && (
          <SurfaceCard className="p-5 sm:p-6 space-y-5 max-w-3xl">
            {aiPreview && (
              <div className="space-y-3">
                <div className="bg-[#F6F5F0] border border-[#E5E5DF] rounded-md p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div className="text-xs">
                    <span className="uppercase tracking-wider text-[#727873] font-semibold block">
                      AI Prediction (Advisory)
                    </span>
                    <p className="text-sm font-medium text-[#202A27] mt-0.5">
                      {aiPreview.detected_category
                        ? `${CATEGORY_LABELS[aiPreview.detected_category]} · Confidence ${formatConfidence(
                            aiPreview.top_confidence
                          )} (${aiPreview.detection_count} detections${
                            aiPreview.inference_ms ? ` · ${Math.round(aiPreview.inference_ms)} ms` : ""
                          })`
                        : "No automated detection exceeded confidence threshold"}
                    </p>
                  </div>
                  {aiPreview.detected_category &&
                    aiPreview.detected_category !== confirmedCategory && (
                      <Button
                        type="button"
                        size="sm"
                        variant="secondary"
                        onClick={() => {
                          setConfirmedCategory(aiPreview.detected_category!);
                          setCategoryVerified(true);
                        }}
                      >
                        Use AI Suggestion
                      </Button>
                    )}
                </div>

                {needsExplicitConfirmation && (
                  <div className="bg-[#F8F3E6] border border-[#E7D8B1] rounded-md p-3.5 text-xs space-y-2">
                    <div className="flex items-start gap-2 text-[#6B4B16]">
                      <AlertTriangle className="w-4 h-4 text-[#C28A32] shrink-0 mt-0.5" />
                      <div>
                        <p className="font-semibold text-[#202A27]">
                          Human Category Confirmation Required
                        </p>
                        <p className="mt-0.5">
                          {aiPreview.confirmation_reason ||
                            "Confidence is moderate or unverified. Confirm the final civic category below."}
                        </p>
                      </div>
                    </div>
                    <label className="inline-flex items-center gap-2 cursor-pointer pt-1 text-[#202A27] font-medium">
                      <input
                        type="checkbox"
                        checked={categoryVerified}
                        onChange={(e) => setCategoryVerified(e.target.checked)}
                        className="w-4 h-4 accent-[#53665A]"
                      />
                      <span>
                        I confirm this complaint belongs to{" "}
                        <strong>{CATEGORY_LABELS[confirmedCategory]}</strong>.
                      </span>
                    </label>
                  </div>
                )}
              </div>
            )}

            <div>
              <span className="block text-xs font-semibold uppercase tracking-wider text-[#53665A] mb-2">
                User-Confirmed Category
              </span>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                {USER_CATEGORIES.map((cat) => (
                  <button
                    key={cat}
                    type="button"
                    onClick={() => setConfirmedCategory(cat)}
                    className={`min-h-[44px] px-3.5 py-2.5 rounded-md border text-left text-xs font-medium flex items-center justify-between transition-colors ${
                      confirmedCategory === cat
                        ? "bg-[#53665A] text-white border-[#53665A]"
                        : "bg-[#FFFFFF] text-[#202A27] border-[#E5E5DF] hover:bg-[#F6F5F0]"
                    }`}
                  >
                    <span>{CATEGORY_LABELS[cat]}</span>
                    {confirmedCategory === cat && <CheckCircle2 className="w-4 h-4 shrink-0" />}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label htmlFor="title" className="block text-xs font-medium text-[#202A27] mb-1.5">
                Complaint Title
              </label>
              <input
                id="title"
                type="text"
                required
                minLength={3}
                maxLength={180}
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g. Deep pothole at FC Road school crossing"
                className="w-full min-h-[44px] px-3 text-sm bg-[#FFFFFF] border border-[#E5E5DF] rounded-md focus:outline-none focus:border-[#53665A]"
              />
            </div>

            <div>
              <label htmlFor="description" className="block text-xs font-medium text-[#202A27] mb-1.5">
                Detailed Description
              </label>
              <textarea
                id="description"
                required
                minLength={5}
                maxLength={3000}
                rows={4}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Describe severity, traffic or safety impact, and nearby landmarks..."
                className="w-full px-3 py-2.5 text-sm bg-[#FFFFFF] border border-[#E5E5DF] rounded-md focus:outline-none focus:border-[#53665A]"
              />
            </div>

            <div className="flex flex-col-reverse sm:flex-row justify-between gap-2 pt-2">
              <Button type="button" variant="secondary" onClick={() => setStep(1)}>
                ← Back
              </Button>
              <Button type="button" onClick={() => setStep(3)}>
                Continue to Location →
              </Button>
            </div>
          </SurfaceCard>
        )}

        {/* Step 3: Location Selection + Map + Final Submit */}
        {step === 3 && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            <SurfaceCard className="lg:col-span-5 p-5 space-y-4">
              <div className="flex items-center justify-between gap-2">
                <h2 className="font-display font-semibold text-base text-[#202A27]">
                  Issue Location
                </h2>
                <Button
                  type="button"
                  size="sm"
                  variant="secondary"
                  loading={locating}
                  onClick={requestGps}
                >
                  <LocateFixed className="w-4 h-4" />
                  Use GPS
                </Button>
              </div>

              <div>
                <label htmlFor="address" className="block text-xs font-medium text-[#202A27] mb-1">
                  Street / Landmark
                </label>
                <input
                  id="address"
                  type="text"
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                  placeholder="e.g. JM Road near Sambhaji Park"
                  className="w-full min-h-[44px] px-3 text-sm bg-[#FFFFFF] border border-[#E5E5DF] rounded-md focus:outline-none focus:border-[#53665A]"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label htmlFor="ward" className="block text-xs font-medium text-[#202A27] mb-1">
                    Ward / Zone
                  </label>
                  <input
                    id="ward"
                    type="text"
                    value={ward}
                    onChange={(e) => setWard(e.target.value)}
                    placeholder="e.g. Shivajinagar"
                    className="w-full min-h-[44px] px-3 text-sm bg-[#FFFFFF] border border-[#E5E5DF] rounded-md focus:outline-none focus:border-[#53665A]"
                  />
                </div>
                <div>
                  <label htmlFor="city" className="block text-xs font-medium text-[#202A27] mb-1">
                    City
                  </label>
                  <input
                    id="city"
                    type="text"
                    value={city}
                    onChange={(e) => setCity(e.target.value)}
                    className="w-full min-h-[44px] px-3 text-sm bg-[#FFFFFF] border border-[#E5E5DF] rounded-md focus:outline-none focus:border-[#53665A]"
                  />
                </div>
              </div>

              <div className="bg-[#F6F5F0] border border-[#E5E5DF] rounded-md p-3 text-xs flex items-center justify-between gap-2">
                <span className="text-[#727873]">
                  Pinned Coordinates
                  {coordsSource === "exif" ? " (from Photo EXIF)" : ""}
                </span>
                <span className="font-medium text-[#202A27] tabular-nums">
                  {coords ? `${coords.lat}, ${coords.lng}` : "Click map or click Use GPS"}
                </span>
              </div>

              {nearby && nearby.nearby_open_count > 0 && (
                <div className="bg-[#F8F3E6] border border-[#E7D8B1] rounded-md p-3 text-xs text-[#6B4B16] space-y-1">
                  <p className="font-semibold text-[#202A27]">
                    {nearby.same_category_open_count > 0
                      ? `${nearby.same_category_open_count} open ${CATEGORY_LABELS[confirmedCategory]} report(s) within 350 m`
                      : `${nearby.nearby_open_count} open civic report(s) within 350 m`}
                  </p>
                  <p>
                    Closest ticket is {nearby.items[0]?.distance_m ?? 0} m away (
                    {nearby.items[0]?.status.replace("_", " ")}, {nearby.items[0]?.priority} priority).
                    Submit only if this is a distinct hazard or new evidence.
                  </p>
                </div>
              )}

              <div className="pt-2 flex flex-col-reverse sm:flex-row justify-between gap-2">
                <Button type="button" variant="secondary" onClick={() => setStep(2)}>
                  ← Back
                </Button>
                <Button type="submit" loading={submitting}>
                  Submit Complaint
                </Button>
              </div>
            </SurfaceCard>

            <div className="lg:col-span-7 space-y-2">
              <p className="text-xs text-[#727873]">
                Click anywhere on the OpenStreetMap canvas to pin exact field coordinates.
              </p>
              <Suspense fallback={<Skeleton className="h-[320px] sm:h-[420px]" />}>
                <ComplaintMap
                  pickLocation={coords}
                  onPickLocation={(c) => {
                    setCoords(c);
                    setCoordsSource("map");
                  }}
                  heightClass="h-[320px] sm:h-[420px]"
                />
              </Suspense>
            </div>
          </div>
        )}
      </form>
    </AppShell>
  );
}
