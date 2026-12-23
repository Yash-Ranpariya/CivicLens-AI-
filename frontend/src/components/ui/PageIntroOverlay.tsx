import { useEffect, useState } from "react";
import { CivicLogo } from "./Primitives";

const INTRO_SESSION_KEY = "civiclens_intro_played_v1";

export function PageIntroOverlay({
  onComplete,
}: {
  onComplete?: () => void;
}) {
  const [phase, setPhase] = useState<"active" | "exiting" | "done">(() => {
    if (typeof window === "undefined") return "done";
    const reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    if (reduced) return "done";
    if (sessionStorage.getItem(INTRO_SESSION_KEY) === "1") return "done";
    return "active";
  });

  useEffect(() => {
    if (phase === "done") {
      onComplete?.();
      return;
    }

    sessionStorage.setItem(INTRO_SESSION_KEY, "1");
    const exitTimer = window.setTimeout(() => {
      setPhase("exiting");
    }, 1250);
    const doneTimer = window.setTimeout(() => {
      setPhase("done");
      onComplete?.();
    }, 1780);

    return () => {
      window.clearTimeout(exitTimer);
      window.clearTimeout(doneTimer);
    };
  }, [phase, onComplete]);

  if (phase === "done") return null;

  const dismiss = () => {
    sessionStorage.setItem(INTRO_SESSION_KEY, "1");
    setPhase("exiting");
    window.setTimeout(() => {
      setPhase("done");
      onComplete?.();
    }, 350);
  };

  return (
    <div
      aria-label="CivicLens AI Launch Sequence"
      className={`fixed inset-0 z-50 bg-[#F6F5F0] flex flex-col items-center justify-center px-6 transition-all duration-500 ease-[cubic-bezier(0.22,1,0.36,1)] ${
        phase === "exiting"
          ? "-translate-y-full opacity-0 pointer-events-none"
          : "translate-y-0 opacity-100"
      }`}
    >
      {/* Subtle architectural corner markers */}
      <div className="absolute inset-6 sm:inset-10 pointer-events-none border border-[#E5E5DF] rounded-lg">
        <span className="absolute -top-px -left-px w-4 h-4 border-t-2 border-l-2 border-[#53665A] rounded-tl" />
        <span className="absolute -top-px -right-px w-4 h-4 border-t-2 border-r-2 border-[#53665A] rounded-tr" />
        <span className="absolute -bottom-px -left-px w-4 h-4 border-b-2 border-l-2 border-[#53665A] rounded-bl" />
        <span className="absolute -bottom-px -right-px w-4 h-4 border-b-2 border-r-2 border-[#53665A] rounded-br" />
      </div>

      <div className="relative flex flex-col items-center text-center max-w-sm w-full">
        {/* Animated Lens Aperture Reticle */}
        <div className="relative w-20 h-20 mb-6 flex items-center justify-center">
          <svg
            viewBox="0 0 80 80"
            className="w-full h-full animate-[spin_6s_linear_infinite]"
            aria-hidden="true"
          >
            <circle
              cx="40"
              cy="40"
              r="34"
              fill="none"
              stroke="#E5E5DF"
              strokeWidth="1.5"
              strokeDasharray="6 6"
            />
            <circle
              cx="40"
              cy="40"
              r="26"
              fill="none"
              stroke="#53665A"
              strokeWidth="2"
              strokeDasharray="42 120"
              strokeLinecap="round"
            />
          </svg>
          <div className="absolute inset-0 flex items-center justify-center">
            <span className="w-3 h-3 rounded-sm bg-[#D9A441] animate-pulse" />
          </div>
        </div>

        <div className="intro-fade-up">
          <CivicLogo />
        </div>

        <p className="text-xs font-medium text-[#727873] tracking-wide mt-3 intro-fade-up">
          YOLOv11n Vision Inspection · Geotagged Civic Triage
        </p>

        {/* Smooth loading progress line */}
        <div className="w-full max-w-[220px] h-1 bg-[#E5E5DF] rounded-full overflow-hidden mt-5">
          <div className="h-full bg-[#53665A] intro-progress-bar" />
        </div>

        <button
          type="button"
          onClick={dismiss}
          className="mt-7 text-xs font-medium text-[#727873] hover:text-[#202A27] px-3 py-2 min-h-[44px] rounded-md transition-colors"
        >
          Skip intro →
        </button>
      </div>
    </div>
  );
}
