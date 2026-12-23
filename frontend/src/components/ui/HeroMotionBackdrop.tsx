import { useEffect, useRef } from "react";

interface TelemetryNode {
  xFrac: number;
  yFrac: number;
  phase: number;
  speed: number;
  kind: "sage" | "amber";
}

const TELEMETRY_NODES: TelemetryNode[] = [
  { xFrac: 0.14, yFrac: 0.24, phase: 0.0, speed: 0.55, kind: "sage" },
  { xFrac: 0.36, yFrac: 0.68, phase: 1.4, speed: 0.45, kind: "amber" },
  { xFrac: 0.52, yFrac: 0.19, phase: 2.3, speed: 0.6, kind: "sage" },
  { xFrac: 0.72, yFrac: 0.78, phase: 3.1, speed: 0.5, kind: "sage" },
  { xFrac: 0.88, yFrac: 0.32, phase: 4.0, speed: 0.65, kind: "amber" },
  { xFrac: 0.26, yFrac: 0.48, phase: 5.1, speed: 0.48, kind: "sage" },
];

export function HeroMotionBackdrop() {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const reducedMotion = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    let rafId = 0;
    let width = 0;
    let height = 0;

    const resize = () => {
      const parent = canvas.parentElement;
      if (!parent) return;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      width = parent.clientWidth;
      height = parent.clientHeight;
      canvas.width = Math.max(1, Math.floor(width * dpr));
      canvas.height = Math.max(1, Math.floor(height * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };

    resize();
    window.addEventListener("resize", resize);

    const start = performance.now();

    const drawFrame = (now: number) => {
      const elapsed = (now - start) / 1000;
      ctx.clearRect(0, 0, width, height);

      // 1. Subtle architectural municipal survey grid
      const gridStep = width < 640 ? 44 : 56;
      ctx.strokeStyle = "rgba(83, 102, 90, 0.065)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      for (let x = 0; x <= width; x += gridStep) {
        ctx.moveTo(x + 0.5, 0);
        ctx.lineTo(x + 0.5, height);
      }
      for (let y = 0; y <= height; y += gridStep) {
        ctx.moveTo(0, y + 0.5);
        ctx.lineTo(width, y + 0.5);
      }
      ctx.stroke();

      // 2. Smooth drifting topographic street-corridor vectors
      ctx.strokeStyle = "rgba(83, 102, 90, 0.09)";
      ctx.lineWidth = 1.25;
      for (let band = 0; band < 3; band++) {
        ctx.beginPath();
        const baseY = height * (0.28 + band * 0.25);
        for (let x = 0; x <= width; x += 24) {
          const wave =
            Math.sin(x * 0.0055 + elapsed * 0.35 + band * 1.3) * 14 +
            Math.cos(x * 0.003 - elapsed * 0.22) * 8;
          const y = baseY + wave;
          if (x === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
      }

      // 3. Soft optical telemetry scan beam moving cleanly left-to-right
      if (!reducedMotion) {
        const sweepX = ((elapsed * 58) % (width + 240)) - 120;
        const grad = ctx.createLinearGradient(sweepX - 80, 0, sweepX + 80, 0);
        grad.addColorStop(0, "rgba(83, 102, 90, 0)");
        grad.addColorStop(0.5, "rgba(83, 102, 90, 0.055)");
        grad.addColorStop(1, "rgba(83, 102, 90, 0)");
        ctx.fillStyle = grad;
        ctx.fillRect(sweepX - 80, 0, 160, height);
      }

      // 4. Geotagged civic issue telemetry beacons + thin connector lines
      ctx.strokeStyle = "rgba(83, 102, 90, 0.08)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      for (let i = 0; i < TELEMETRY_NODES.length - 1; i++) {
        const a = TELEMETRY_NODES[i];
        const b = TELEMETRY_NODES[i + 1];
        ctx.moveTo(a.xFrac * width, a.yFrac * height);
        ctx.lineTo(b.xFrac * width, b.yFrac * height);
      }
      ctx.stroke();

      for (const node of TELEMETRY_NODES) {
        const nx = node.xFrac * width;
        const ny = node.yFrac * height;
        const pulse = reducedMotion ? 0.4 : (elapsed * node.speed + node.phase) % 1;
        const ringRadius = 5 + pulse * 26;
        const ringAlpha = (1 - pulse) * 0.24;
        const rgb = node.kind === "amber" ? "217, 164, 65" : "83, 102, 90";

        ctx.strokeStyle = `rgba(${rgb}, ${ringAlpha.toFixed(3)})`;
        ctx.lineWidth = 1.25;
        ctx.beginPath();
        ctx.arc(nx, ny, ringRadius, 0, Math.PI * 2);
        ctx.stroke();

        ctx.fillStyle = `rgba(${rgb}, 0.36)`;
        ctx.beginPath();
        ctx.arc(nx, ny, 3, 0, Math.PI * 2);
        ctx.stroke();
        ctx.fill();
      }

      if (!reducedMotion) {
        rafId = window.requestAnimationFrame(drawFrame);
      }
    };

    rafId = window.requestAnimationFrame(drawFrame);
    return () => {
      window.removeEventListener("resize", resize);
      window.cancelAnimationFrame(rafId);
    };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className="absolute inset-0 w-full h-full pointer-events-none select-none"
    />
  );
}
