import { useEffect, useState } from "react";
import { Cpu, ScanSearch, Upload } from "lucide-react";
import { api, ApiError } from "../api/client";
import { useToast } from "../context/ToastContext";
import type { AIDetectResponse, AIModelsStatusResponse } from "../types/api";
import { MODEL_TASK_LABELS } from "../lib/format";
import { AppShell } from "../components/layout/AppShell";
import { Button, SurfaceCard } from "../components/ui/Primitives";
import { AnnotatedImageViewer } from "../components/ai/AnnotatedImageViewer";

export function AiInspectorPage() {
  const { pushToast } = useToast();
  const [modelsInfo, setModelsInfo] = useState<AIModelsStatusResponse | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [selectedTasks, setSelectedTasks] = useState<string>("all");
  const [conf, setConf] = useState<number>(0.25);
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState<AIDetectResponse | null>(null);

  useEffect(() => {
    api
      .getAiModels()
      .then(setModelsInfo)
      .catch(() => {
        // Keep null if offline
      });
  }, []);

  const handleFile = (chosen?: File) => {
    if (!chosen) return;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(chosen);
    setPreviewUrl(URL.createObjectURL(chosen));
    setResult(null);
  };

  const runScan = async () => {
    if (!file) return;
    setRunning(true);
    try {
      const res = await api.detectImage(file, {
        tasks: selectedTasks === "all" ? undefined : selectedTasks,
        conf,
      });
      setResult(res);
      pushToast({
        kind: "success",
        title: "Detection complete",
        message: `${res.detection_count} region(s) logged to model_predictions.`,
      });
    } catch (err) {
      pushToast({
        kind: "error",
        title: "Detection failed",
        message: err instanceof ApiError ? err.message : "Could not process image.",
      });
    } finally {
      setRunning(false);
    }
  };

  return (
    <AppShell
      title="AI Detection Results & Inspection"
      subtitle="Run multi-task YOLOv11n inference on field photographs and inspect bounding-box telemetry."
    >
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-4 space-y-4">
          <SurfaceCard className="p-5 space-y-4">
            <h2 className="font-display font-semibold text-base text-[#202A27]">
              Upload & Parameters
            </h2>

            <label className="block cursor-pointer border-2 border-dashed border-[#D5D5CC] bg-[#F6F5F0] rounded-lg p-5 text-center hover:border-[#53665A] transition-colors">
              <Upload className="w-5 h-5 text-[#53665A] mx-auto mb-2" />
              <span className="text-sm font-medium text-[#202A27] block">
                {file ? file.name : "Select field photograph"}
              </span>
              <span className="text-xs text-[#727873] mt-1 block">JPG, PNG, or WEBP</span>
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                className="sr-only"
                onChange={(e) => handleFile(e.target.files?.[0])}
              />
            </label>

            <div>
              <label htmlFor="taskSelect" className="block text-xs font-medium text-[#202A27] mb-1.5">
                Target Detection Models
              </label>
              <select
                id="taskSelect"
                value={selectedTasks}
                onChange={(e) => setSelectedTasks(e.target.value)}
                className="w-full min-h-[44px] px-3 text-sm bg-[#FFFFFF] border border-[#E5E5DF] rounded-md focus:outline-none focus:border-[#53665A]"
              >
                <option value="all">All Loaded Models</option>
                <option value="pothole">Pothole & Road Damage Only</option>
                <option value="garbage">Garbage & Waste Only</option>
                <option value="water_leakage">Water Leakage Only</option>
              </select>
            </div>

            <div>
              <div className="flex items-center justify-between text-xs mb-1.5">
                <label htmlFor="confSlider" className="font-medium text-[#202A27]">
                  Confidence Threshold
                </label>
                <span className="tabular-nums font-semibold text-[#53665A]">
                  {Math.round(conf * 100)}%
                </span>
              </div>
              <input
                id="confSlider"
                type="range"
                min={0.1}
                max={0.85}
                step={0.05}
                value={conf}
                onChange={(e) => setConf(Number(e.target.value))}
                className="w-full accent-[#53665A]"
              />
            </div>

            <Button
              onClick={() => void runScan()}
              disabled={!file}
              loading={running}
              className="w-full"
            >
              <ScanSearch className="w-4 h-4" />
              Run Visual Inspection
            </Button>
          </SurfaceCard>

          <SurfaceCard className="p-5 space-y-3">
            <h2 className="font-display font-semibold text-sm text-[#202A27] flex items-center gap-2">
              <Cpu className="w-4 h-4 text-[#53665A]" />
              Loaded Inference Registry
            </h2>

            {modelsInfo ? (
              <div className="space-y-2 text-xs">
                <div className="flex items-center justify-between text-[#727873]">
                  <span>Compute Device</span>
                  <span className="font-medium text-[#202A27]">
                    {modelsInfo.device === "0" ? "CUDA GPU (cuda:0)" : modelsInfo.device}
                  </span>
                </div>
                {Object.entries(modelsInfo.loaded_models).map(([key, info]) => (
                  <div key={key} className="bg-[#F6F5F0] border border-[#E5E5DF] rounded p-2.5">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-[#202A27]">
                        {MODEL_TASK_LABELS[key] || key}
                      </span>
                      <span className="text-[#477B5C] font-medium">Ready</span>
                    </div>
                    <p className="text-[11px] text-[#727873] mt-1">
                      Classes: {info.classes.join(", ")}
                    </p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-[#727873]">Fetching active model status...</p>
            )}
          </SurfaceCard>
        </div>

        <SurfaceCard className="lg:col-span-8 p-5">
          <h2 className="font-display font-semibold text-base text-[#202A27] mb-3">
            Technical Inspection Output
          </h2>
          <AnnotatedImageViewer imageUrl={previewUrl} result={result} />
        </SurfaceCard>
      </div>
    </AppShell>
  );
}
