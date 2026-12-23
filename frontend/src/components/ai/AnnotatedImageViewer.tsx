import { useState } from "react";
import { AlertCircle, Cpu, Layers } from "lucide-react";
import type { AIDetectResponse, DetectionBox } from "../../types/api";
import { CATEGORY_LABELS, formatConfidence } from "../../lib/format";

const TASK_COLORS: Record<string, string> = {
  pothole: "#53665A",
  garbage: "#C28A32",
  water_leakage: "#477B5C",
};

export function AnnotatedImageViewer({
  imageUrl,
  result,
  compact = false,
}: {
  imageUrl: string | null;
  result: AIDetectResponse | null;
  compact?: boolean;
}) {
  const [viewMode, setViewMode] = useState<"split" | "annotated" | "original">("split");
  const [naturalSize, setNaturalSize] = useState<{ w: number; h: number } | null>(null);

  if (!imageUrl) {
    return (
      <div className="bg-[#F6F5F0] border border-[#E5E5DF] rounded-lg p-8 text-center text-sm text-[#727873]">
        No image attached to this record.
      </div>
    );
  }

  const detections: DetectionBox[] = result?.detections || [];
  const imgW = result?.image_size?.width || naturalSize?.w || 1;
  const imgH = result?.image_size?.height || naturalSize?.h || 1;

  const renderOverlayFrame = (showBoxes: boolean, label: string) => (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between text-xs text-[#727873]">
        <span className="font-medium text-[#202A27]">{label}</span>
        {showBoxes && (
          <span className="tabular-nums">
            {detections.length} detection{detections.length === 1 ? "" : "s"}
          </span>
        )}
      </div>
      <div className="relative w-full overflow-hidden rounded-md border border-[#E5E5DF] bg-[#EFECE4]">
        <img
          src={imageUrl}
          alt={label}
          onLoad={(e) => {
            const img = e.currentTarget;
            setNaturalSize({ w: img.naturalWidth, h: img.naturalHeight });
          }}
          className={`w-full block object-contain ${compact ? "max-h-72" : "max-h-[420px]"}`}
        />
        {showBoxes && detections.length > 0 && (
          <svg
            viewBox={`0 0 ${imgW} ${imgH}`}
            preserveAspectRatio="xMidYMid meet"
            className="absolute inset-0 w-full h-full pointer-events-none"
            aria-label="YOLO Bounding Box Overlay"
          >
            {detections.map((det, idx) => {
              const [x1, y1, x2, y2] = det.bbox_xyxy;
              const bw = Math.max(2, x2 - x1);
              const bh = Math.max(2, y2 - y1);
              const color = TASK_COLORS[det.task] || "#53665A";
              const labelY = y1 > 26 ? y1 - 24 : y1 + 2;
              const labelText = `${det.display_label} ${(det.confidence * 100).toFixed(1)}%`;
              const rectW = Math.min(imgW - x1, Math.max(120, labelText.length * 8.5));
              return (
                <g key={`${det.class_name}-${idx}`}>
                  <rect
                    x={x1}
                    y={y1}
                    width={bw}
                    height={bh}
                    fill={`${color}18`}
                    stroke={color}
                    strokeWidth={Math.max(2, imgW * 0.004)}
                  />
                  <rect x={x1} y={labelY} width={rectW} height={22} fill={color} rx={2} />
                  <text
                    x={x1 + 6}
                    y={labelY + 15}
                    fill="#FFFFFF"
                    fontSize={12}
                    fontWeight="600"
                    fontFamily="Inter, sans-serif"
                  >
                    {labelText}
                  </text>
                </g>
              );
            })}
          </svg>
        )}
      </div>
    </div>
  );

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="inline-flex rounded-md border border-[#E5E5DF] bg-[#F6F5F0] p-0.5">
          {(["split", "annotated", "original"] as const).map((mode) => (
            <button
              key={mode}
              type="button"
              onClick={() => setViewMode(mode)}
              className={`px-3 py-1.5 text-xs font-medium rounded min-h-[36px] capitalize transition-colors ${
                viewMode === mode
                  ? "bg-[#FFFFFF] text-[#202A27] border border-[#E5E5DF]"
                  : "text-[#727873] hover:text-[#202A27]"
              }`}
            >
              {mode === "split" ? "Side-by-Side" : mode}
            </button>
          ))}
        </div>

        {result && (
          <div className="flex flex-wrap items-center gap-3 text-xs text-[#727873]">
            <span className="inline-flex items-center gap-1.5">
              <Cpu className="w-3.5 h-3.5 text-[#53665A]" />
              Models:{" "}
              <strong className="text-[#202A27] font-medium">
                {result.available_models.join(", ") || "—"}
              </strong>
            </span>
            {result.image_size && (
              <span className="tabular-nums">
                {result.image_size.width} × {result.image_size.height} px
              </span>
            )}
          </div>
        )}
      </div>

      {viewMode === "split" ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {renderOverlayFrame(false, "Original Photograph")}
          {renderOverlayFrame(true, "AI Annotated Output")}
        </div>
      ) : viewMode === "annotated" ? (
        renderOverlayFrame(true, "AI Annotated Output")
      ) : (
        renderOverlayFrame(false, "Original Photograph")
      )}

      {result && (
        <div className="bg-[#F6F5F0] border border-[#E5E5DF] rounded-md p-3.5 space-y-3">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
            <div>
              <span className="text-[#727873] block">Detected Category</span>
              <span className="font-semibold text-[#202A27] mt-0.5 block">
                {result.detected_category ? CATEGORY_LABELS[result.detected_category] : "None detected"}
              </span>
            </div>
            <div>
              <span className="text-[#727873] block">Top Confidence</span>
              <span className="font-semibold text-[#202A27] tabular-nums mt-0.5 block">
                {formatConfidence(result.top_confidence)}
              </span>
            </div>
            <div>
              <span className="text-[#727873] block">Detection Count</span>
              <span className="font-semibold text-[#202A27] tabular-nums mt-0.5 block">
                {result.detection_count}
              </span>
            </div>
            <div>
              <span className="text-[#727873] block">Architecture</span>
              <span className="font-semibold text-[#202A27] mt-0.5 block">YOLOv11n</span>
            </div>
          </div>

          {detections.length > 0 ? (
            <div className="border-t border-[#E5E5DF] pt-3 space-y-1.5">
              <p className="text-xs font-medium text-[#202A27] flex items-center gap-1.5">
                <Layers className="w-3.5 h-3.5 text-[#53665A]" />
                Detected Regions
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {detections.map((d, i) => (
                  <div
                    key={`${d.class_name}-${i}`}
                    className="bg-[#FFFFFF] border border-[#E5E5DF] rounded px-3 py-2 flex items-center justify-between gap-2 text-xs"
                  >
                    <div className="min-w-0">
                      <p className="font-medium text-[#202A27] truncate">{d.display_label}</p>
                      <p className="text-[11px] text-[#727873] tabular-nums">
                        Task: {d.task} · Box [{d.bbox_xyxy.map((v) => Math.round(v)).join(", ")}]
                      </p>
                    </div>
                    <span className="font-semibold text-[#53665A] tabular-nums shrink-0">
                      {(d.confidence * 100).toFixed(1)}%
                    </span>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <p className="text-xs text-[#727873] border-t border-[#E5E5DF] pt-2.5 flex items-center gap-1.5">
              <AlertCircle className="w-3.5 h-3.5 text-[#C28A32] shrink-0" />
              No bounding boxes exceeded the confidence threshold on this image.
            </p>
          )}
        </div>
      )}
    </div>
  );
}
