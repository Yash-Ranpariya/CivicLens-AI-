"""Evaluate trained CivicLens AI YOLO models on validation and test splits."""

from __future__ import annotations

import argparse
import os
import shutil
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import yaml

from common import PROJECT_ROOT, utc_now_iso, write_json

os.environ.setdefault("YOLO_CONFIG_DIR", str(PROJECT_ROOT / ".ultralytics"))
from ultralytics import YOLO  # noqa: E402


def compute_f1(precision: float, recall: float) -> float:
    """Compute harmonic mean F1 score safely."""
    denom = precision + recall
    return (2.0 * precision * recall / denom) if denom > 0 else 0.0


def plot_per_class_bar(
    class_metrics: list[dict[str, Any]], out_path: Path, title: str
) -> None:
    """Save bar chart of Precision, Recall, F1, and mAP50 per class."""
    if not class_metrics:
        return
    names = [m["class_name"] for m in class_metrics]
    x = np.arange(len(names))
    w = 0.2

    fig, ax = plt.subplots(figsize=(max(8, len(names) * 1.6), 5))
    ax.bar(x - 1.5 * w, [m["precision"] for m in class_metrics], w, label="Precision")
    ax.bar(x - 0.5 * w, [m["recall"] for m in class_metrics], w, label="Recall")
    ax.bar(x + 0.5 * w, [m["f1"] for m in class_metrics], w, label="F1")
    ax.bar(x + 1.5 * w, [m["map50"] for m in class_metrics], w, label="mAP@50")
    ax.set_xticks(x)
    ax.set_xticklabels(names)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Score")
    ax.set_title(title)
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def evaluate_model(
    config_path: Path,
    split: str = "test",
    imgsz_override: int | None = None,
    batch_override: int | None = None,
    device_override: str | None = None,
) -> dict[str, Any]:
    """Run Ultralytics val() on specified split and extract exact metrics + confusion matrix."""
    with config_path.open("r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    task_name = cfg["task_name"]
    model_path = PROJECT_ROOT / cfg["output_model_path"]
    if not model_path.exists():
        raise FileNotFoundError(
            f"Cannot evaluate '{task_name}': trained weights not found at {model_path}"
        )

    data_yaml = PROJECT_ROOT / cfg["data_yaml"]
    if not data_yaml.exists():
        raise FileNotFoundError(f"Missing dataset YAML: {data_yaml}")

    use_cuda = torch.cuda.is_available()
    device = device_override or ("0" if use_cuda else "cpu")
    imgsz = imgsz_override or (cfg["imgsz_gpu"] if device != "cpu" else cfg["imgsz_cpu"])
    batch = batch_override or (cfg["batch_gpu"] if device != "cpu" else 32)
    out_dir = model_path.parent

    model = YOLO(str(model_path))
    metrics = model.val(
        data=str(data_yaml),
        split=split,
        imgsz=imgsz,
        batch=batch,
        device=device,
        workers=0 if os.name == "nt" else 2,
        project=str(PROJECT_ROOT / "runs"),
        name=f"{task_name}_eval_{split}",
        exist_ok=True,
        plots=True,
    )

    p_mean = float(metrics.box.mp)
    r_mean = float(metrics.box.mr)
    f1_mean = compute_f1(p_mean, r_mean)
    map50 = float(metrics.box.map50)
    map50_95 = float(metrics.box.map)

    names = model.names
    per_class: list[dict[str, Any]] = []
    for idx, cid in enumerate(metrics.box.ap_class_index):
        cid_int = int(cid)
        p_i, r_i, ap50_i, ap_i = metrics.box.class_result(idx)
        per_class.append(
            {
                "class_id": cid_int,
                "class_name": names[cid_int],
                "precision": round(float(p_i), 6),
                "recall": round(float(r_i), 6),
                "f1": round(compute_f1(float(p_i), float(r_i)), 6),
                "map50": round(float(ap50_i), 6),
                "map50_95": round(float(ap_i), 6),
            }
        )

    save_dir = Path(metrics.save_dir)
    for fname in (
        "confusion_matrix.png",
        "confusion_matrix_normalized.png",
        "BoxPR_curve.png",
        "BoxF1_curve.png",
        "PR_curve.png",
        "F1_curve.png",
    ):
        src = save_dir / fname
        if src.exists():
            shutil.copy2(src, out_dir / f"{split}_{fname}")

    bar_png = out_dir / f"{split}_per_class_metrics.png"
    plot_per_class_bar(
        per_class,
        bar_png,
        f"{task_name} ({split} split): Per-Class Detection Metrics",
    )

    cm_matrix = (
        metrics.confusion_matrix.matrix.tolist()
        if hasattr(metrics, "confusion_matrix") and metrics.confusion_matrix is not None
        else None
    )

    payload = {
        "task_name": task_name,
        "split": split,
        "evaluated_at_utc": utc_now_iso(),
        "model_path": str(model_path.relative_to(PROJECT_ROOT)),
        "device": device,
        "imgsz": imgsz,
        "overall": {
            "precision": round(p_mean, 6),
            "recall": round(r_mean, 6),
            "f1": round(f1_mean, 6),
            "mAP50": round(map50, 6),
            "mAP50_95": round(map50_95, 6),
        },
        "per_class": per_class,
        "confusion_matrix_matrix": cm_matrix,
        "eval_dir": str(save_dir.relative_to(PROJECT_ROOT)),
        "per_class_chart": str(bar_png.relative_to(PROJECT_ROOT)),
    }
    write_json(out_dir / f"evaluation_{split}.json", payload)
    print(
        f"[{task_name}][{split}] P={p_mean:.4f} R={r_mean:.4f} "
        f"F1={f1_mean:.4f} mAP50={map50:.4f} mAP50-95={map50_95:.4f}"
    )
    return payload


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="CivicLens AI YOLO evaluator")
    parser.add_argument("--config", required=True)
    parser.add_argument("--split", default="test", choices=["val", "test"])
    parser.add_argument("--imgsz", type=int, default=None)
    parser.add_argument("--batch", type=int, default=None)
    parser.add_argument("--device", default=None)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    evaluate_model(
        config_path=PROJECT_ROOT / args.config,
        split=args.split,
        imgsz_override=args.imgsz,
        batch_override=args.batch,
        device_override=args.device,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
