"""Train separate Ultralytics YOLO models for CivicLens AI on READY datasets only."""

from __future__ import annotations

import argparse
import os
import re
import shutil
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import torch
import yaml

from common import PROJECT_ROOT, VALIDATION_FILE, read_json, utc_now_iso, write_json

# Keep Ultralytics settings inside workspace to avoid OS profile permission issues
os.environ.setdefault("YOLO_CONFIG_DIR", str(PROJECT_ROOT / ".ultralytics"))
from ultralytics import YOLO  # noqa: E402

AUDIT_REPORT_PATH = PROJECT_ROOT / "DATASET_AUDIT_REPORT.md"


def parse_audit_readiness() -> dict[str, str]:
    """Parse Section 5 READY / NOT READY verdicts from DATASET_AUDIT_REPORT.md."""
    if not AUDIT_REPORT_PATH.exists():
        raise FileNotFoundError(
            f"Missing {AUDIT_REPORT_PATH}. Run Phase 2 audit before training."
        )
    text = AUDIT_REPORT_PATH.read_text(encoding="utf-8")
    readiness: dict[str, str] = {}
    # Match lines like: 1. **RDD2022 (`road_damage`):** **READY**
    for match in re.finditer(
        r"\(`([^`]+)`\):\*\*\s+\*\*(READY|NOT READY)\*\*", text
    ):
        dataset_key, status = match.group(1), match.group(2)
        readiness[dataset_key] = status
    return readiness


def detect_compute_device() -> dict[str, Any]:
    """Inspect CUDA GPU availability and select safe memory-aware defaults."""
    cuda_ok = torch.cuda.is_available()
    if cuda_ok:
        props = torch.cuda.get_device_properties(0)
        vram_gb = round(props.total_memory / (1024**3), 2)
        batch = 16 if vram_gb >= 6.0 else 8
        return {
            "device": "0",
            "gpu_name": props.name,
            "vram_gb": vram_gb,
            "recommended_imgsz": 640,
            "recommended_batch": batch,
            "amp": True,
            # Windows spawns separate Python processes per worker, duplicating CUDA DLL commit size
            "workers": 0 if os.name == "nt" else 2,
        }
    return {
        "device": "cpu",
        "gpu_name": None,
        "vram_gb": 0.0,
        "recommended_imgsz": 416,
        "recommended_batch": 16,
        "amp": False,
        "workers": 0,
    }


def plot_training_curves(results_csv: Path, out_dir: Path, task_name: str) -> list[str]:
    """Plot train/val losses and validation precision/recall/mAP curves from results.csv."""
    if not results_csv.exists():
        return []
    df = pd.read_csv(results_csv)
    df.columns = [c.strip() for c in df.columns]
    epochs = df["epoch"] if "epoch" in df.columns else range(1, len(df) + 1)
    saved_plots: list[str] = []

    # 1. Losses plot
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    loss_pairs = [
        ("train/box_loss", "val/box_loss", "Box Loss"),
        ("train/cls_loss", "val/cls_loss", "Classification Loss"),
        ("train/dfl_loss", "val/dfl_loss", "DFL Loss"),
    ]
    for ax, (tr_col, va_col, title) in zip(axes, loss_pairs):
        if tr_col in df.columns:
            ax.plot(epochs, df[tr_col], marker="o", label="Train")
        if va_col in df.columns:
            ax.plot(epochs, df[va_col], marker="s", label="Val")
        ax.set_title(f"{task_name}: {title}")
        ax.set_xlabel("Epoch")
        ax.set_ylabel("Loss")
        ax.grid(True, alpha=0.3)
        ax.legend()
    fig.tight_layout()
    loss_png = out_dir / "training_loss_curves.png"
    fig.savefig(loss_png, dpi=150)
    plt.close(fig)
    saved_plots.append(str(loss_png.relative_to(PROJECT_ROOT)))

    # 2. Validation metrics plot
    fig, ax = plt.subplots(figsize=(8, 4.8))
    metric_cols = [
        ("metrics/precision(B)", "Precision"),
        ("metrics/recall(B)", "Recall"),
        ("metrics/mAP50(B)", "mAP@50"),
        ("metrics/mAP50-95(B)", "mAP@50-95"),
    ]
    for col, label in metric_cols:
        if col in df.columns:
            ax.plot(epochs, df[col], marker="o", label=label)
    ax.set_title(f"{task_name}: Validation Detection Metrics per Epoch")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Score")
    ax.set_ylim(0, 1.05)
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    met_png = out_dir / "validation_metrics_curves.png"
    fig.savefig(met_png, dpi=150)
    plt.close(fig)
    saved_plots.append(str(met_png.relative_to(PROJECT_ROOT)))

    return saved_plots


def train_from_config(
    config_path: Path,
    epochs_override: int | None = None,
    imgsz_override: int | None = None,
    batch_override: int | None = None,
    fraction_override: float = 1.0,
    device_override: str | None = None,
    resume: bool = False,
) -> dict[str, Any]:
    """Validate dataset readiness, run YOLO training, verify best.pt, and save plots."""
    with config_path.open("r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    task_name = cfg["task_name"]
    dataset_key = cfg["dataset_key"]
    readiness = parse_audit_readiness()
    status = readiness.get(dataset_key, "UNKNOWN")
    if status != "READY":
        raise RuntimeError(
            f"Refusing to train '{task_name}' on dataset '{dataset_key}': "
            f"DATASET_AUDIT_REPORT.md marks it '{status}' (must be 'READY')."
        )

    val_report = read_json(VALIDATION_FILE, {})
    ds_val = val_report.get("datasets", {}).get(dataset_key, {})
    if not ds_val.get("passed", False) or ds_val.get("leakage_detected", True):
        raise RuntimeError(
            f"Dataset '{dataset_key}' failed validation or has data leakage in {VALIDATION_FILE}."
        )

    data_yaml = PROJECT_ROOT / cfg["data_yaml"]
    if not data_yaml.exists():
        raise FileNotFoundError(f"Missing dataset YAML: {data_yaml}")

    hw = detect_compute_device()
    device = device_override or hw["device"]
    is_gpu = device != "cpu"
    imgsz = imgsz_override or (cfg["imgsz_gpu"] if is_gpu else hw["recommended_imgsz"])
    batch = batch_override or (cfg["batch_gpu"] if is_gpu else hw["recommended_batch"])
    epochs = epochs_override or int(cfg["epochs"])

    weights_path = PROJECT_ROOT / cfg["pretrained_weights"]
    weights_arg = str(weights_path if weights_path.exists() else weights_path.name)

    run_dir = PROJECT_ROOT / "runs" / task_name
    out_model_path = PROJECT_ROOT / cfg["output_model_path"]
    out_dir = out_model_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    print(
        f"[{task_name}] Training on dataset='{dataset_key}' (READY) | "
        f"device={device} | imgsz={imgsz} | batch={batch} | epochs={epochs} | fraction={fraction_override} | resume={resume}"
    )

    last_ckpt = run_dir / "weights" / "last.pt"
    if resume and last_ckpt.exists():
        print(f"[{task_name}] Resuming from checkpoint: {last_ckpt}")
        model = YOLO(str(last_ckpt))
        model.train(resume=True, workers=hw["workers"])
    else:
        model = YOLO(weights_arg)
        model.train(
            data=str(data_yaml),
            epochs=epochs,
            patience=int(cfg.get("patience", 10)),
            imgsz=imgsz,
            batch=batch,
            device=device,
            amp=hw["amp"] if is_gpu else False,
            workers=hw["workers"],
            optimizer=cfg.get("optimizer", "auto"),
            lr0=float(cfg.get("lr0", 0.01)),
            lrf=float(cfg.get("lrf", 0.01)),
            weight_decay=float(cfg.get("weight_decay", 0.0005)),
            hsv_h=float(cfg.get("hsv_h", 0.015)),
            hsv_s=float(cfg.get("hsv_s", 0.7)),
            hsv_v=float(cfg.get("hsv_v", 0.4)),
            degrees=float(cfg.get("degrees", 0.0)),
            translate=float(cfg.get("translate", 0.1)),
            scale=float(cfg.get("scale", 0.5)),
            fliplr=float(cfg.get("fliplr", 0.5)),
            mosaic=float(cfg.get("mosaic", 1.0)),
            mixup=float(cfg.get("mixup", 0.0)),
            close_mosaic=int(cfg.get("close_mosaic", 5)),
            seed=int(cfg.get("seed", 42)),
            deterministic=True,
            save=True,
            save_period=int(cfg.get("save_period", 1)),
            fraction=float(fraction_override),
            project=str(PROJECT_ROOT / "runs"),
            name=task_name,
            exist_ok=True,
            plots=True,
        )

    # Locate Ultralytics run directory (Ultralytics may place under project/name or runs/detect/...)
    save_dir = Path(model.trainer.save_dir)
    trained_best = save_dir / "weights" / "best.pt"
    trained_last = save_dir / "weights" / "last.pt"
    if not trained_best.exists():
        raise FileNotFoundError(f"Training completed but {trained_best} was not created")

    shutil.copy2(trained_best, out_model_path)
    if trained_last.exists():
        shutil.copy2(trained_last, out_dir / "last.pt")

    results_csv = save_dir / "results.csv"
    if results_csv.exists():
        shutil.copy2(results_csv, out_dir / "results.csv")
    plots = plot_training_curves(results_csv, out_dir, task_name)

    # Copy confusion matrix & PR plots from Ultralytics if generated
    for artifact_name in (
        "confusion_matrix.png",
        "confusion_matrix_normalized.png",
        "results.png",
        "BoxPR_curve.png",
        "BoxF1_curve.png",
        "PR_curve.png",
        "F1_curve.png",
    ):
        cand = save_dir / artifact_name
        if cand.exists():
            shutil.copy2(cand, out_dir / artifact_name)

    df_res = pd.read_csv(results_csv) if results_csv.exists() else pd.DataFrame()
    if not df_res.empty:
        df_res.columns = [c.strip() for c in df_res.columns]

    summary = {
        "task_name": task_name,
        "dataset_key": dataset_key,
        "trained_at_utc": utc_now_iso(),
        "hardware": hw,
        "device_used": device,
        "imgsz": imgsz,
        "batch": batch,
        "epochs_configured": epochs,
        "epochs_completed": int(len(df_res)) if not df_res.empty else 0,
        "fraction": fraction_override,
        "pretrained_weights": str(weights_path.relative_to(PROJECT_ROOT)),
        "saved_best_pt": str(out_model_path.relative_to(PROJECT_ROOT)),
        "best_pt_bytes": out_model_path.stat().st_size,
        "run_dir": str(save_dir.relative_to(PROJECT_ROOT)),
        "generated_plots": plots,
        "epoch_history": df_res.to_dict(orient="records") if not df_res.empty else [],
    }
    write_json(out_dir / "training_metrics.json", summary)
    print(f"[{task_name}] Verified saved model: {out_model_path} ({out_model_path.stat().st_size} bytes)")
    return summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="CivicLens AI YOLO trainer")
    parser.add_argument(
        "--config",
        required=True,
        help="Path to training YAML config (e.g. configs/train_pothole.yaml)",
    )
    parser.add_argument("--epochs", type=int, default=None)
    parser.add_argument("--imgsz", type=int, default=None)
    parser.add_argument("--batch", type=int, default=None)
    parser.add_argument("--fraction", type=float, default=1.0)
    parser.add_argument("--device", default=None)
    parser.add_argument("--resume", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    train_from_config(
        config_path=PROJECT_ROOT / args.config,
        epochs_override=args.epochs,
        imgsz_override=args.imgsz,
        batch_override=args.batch,
        fraction_override=args.fraction,
        device_override=args.device,
        resume=args.resume,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
