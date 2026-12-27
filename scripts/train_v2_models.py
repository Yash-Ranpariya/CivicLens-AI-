"""Controlled v2 model training & held-out test evaluation (one task at a time).

Safety guarantees:
- Trains strictly on data/processed/<task>_v2 train/val splits.
- Evaluates strictly on untouched test splits at identical inference settings (imgsz=640, batch=8, workers=0).
- Never overwrites active models/<task>/best.pt unless candidate strictly beats baseline test mAP@50,
  and always backs up existing best.pt before promotion.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

import torch
from ultralytics import YOLO

ROOT = Path(r"c:\Users\yashr\Downloads\civil")
RUNS_DIR = Path(r"D:\civiclens_runs")
os.environ.setdefault("YOLO_CONFIG_DIR", str(ROOT / ".ultralytics"))
os.environ.setdefault("YOLO_AUTOINSTALL", "false")


SPECS = {
    "garbage_v2": {
        "data_yaml": ROOT / "data" / "processed" / "garbage_v2" / "data.yaml",
        "base_weights": ROOT / "models" / "pretrained" / "yolo11s.pt",
        "active_best": ROOT / "models" / "garbage" / "best.pt",
        "backup_best": ROOT / "models" / "garbage" / "best_v1_yolo11n_backup.pt",
        "run_name": "garbage_v2_yolo11s",
        "train_kwargs": dict(
            epochs=30,
            patience=8,
            imgsz=640,
            batch=6,
            optimizer="AdamW",
            lr0=0.0012,
            lrf=0.01,
            cos_lr=True,
            warmup_epochs=3.0,
            mosaic=0.8,
            mixup=0.0,
            copy_paste=0.2,
            erasing=0.0,
            degrees=8.0,
            scale=0.5,
            close_mosaic=6,
        ),
    },
    "pothole_v2": {
        "data_yaml": ROOT / "data" / "processed" / "pothole_v2" / "data.yaml",
        "base_weights": ROOT / "models" / "pothole" / "best.pt",
        "active_best": ROOT / "models" / "pothole" / "best.pt",
        "backup_best": ROOT / "models" / "pothole" / "best_v1_yolo11n_backup.pt",
        "run_name": "pothole_v2_yolo11n",
        "disable_cudnn_train": True,
        "train_kwargs": dict(
            epochs=6,
            patience=3,
            imgsz=640,
            batch=4,
            max_det=60,
            optimizer="AdamW",
            lr0=0.0004,
            lrf=0.05,
            cos_lr=True,
            warmup_epochs=0.5,
            mosaic=0.0,
            mixup=0.0,
            copy_paste=0.0,
            erasing=0.0,
            auto_augment=None,
            close_mosaic=0,
        ),
    },
}


def eval_test(weights: Path, data_yaml: Path) -> dict:
    model = YOLO(str(weights))
    metrics = model.val(
        data=str(data_yaml),
        split="test",
        imgsz=640,
        batch=8,
        workers=0,
        plots=False,
        verbose=False,
    )
    box = metrics.box
    p = float(box.mp)
    r = float(box.mr)
    f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
    per_class = []
    names = model.names or {}
    for i, ap_idx in enumerate(metrics.ap_class_index):
        cid = int(ap_idx)
        cp = float(box.p[i])
        cr = float(box.r[i])
        cf1 = (2 * cp * cr / (cp + cr)) if (cp + cr) > 0 else 0.0
        per_class.append({
            "class_id": cid,
            "name": str(names.get(cid, cid)),
            "precision": round(cp, 4),
            "recall": round(cr, 4),
            "f1": round(cf1, 4),
            "mAP50": round(float(box.ap50[i]), 4),
            "mAP50_95": round(float(box.ap[i]), 4),
        })
    out = {
        "weights": str(weights),
        "size_bytes": weights.stat().st_size,
        "precision": round(p, 4),
        "recall": round(r, 4),
        "f1": round(f1, 4),
        "mAP50": round(float(box.map50), 4),
        "mAP50_95": round(float(box.map), 4),
        "per_class": per_class,
    }
    import gc
    del model, metrics
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task", required=True, choices=sorted(SPECS.keys()))
    parser.add_argument("--mode", default="all", choices=["all", "train_only", "eval_only"])
    parser.add_argument("--resume", action="store_true", help="Resume from last.pt if present")
    args = parser.parse_args()

    cfg = SPECS[args.task]
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    if args.mode in ("all", "train_only"):
        import faulthandler
        import gc
        import ultralytics.data.build as ubuild

        faulthandler.enable()
        ubuild.PIN_MEMORY = False
        if cfg.get("disable_cudnn_train", False):
            torch.backends.cudnn.enabled = False
        batch_counter = {"n": 0}

        def _on_batch_end(_trainer) -> None:
            batch_counter["n"] += 1
            if batch_counter["n"] % 500 == 0:
                gc.collect()

        last_ckpt = RUNS_DIR / cfg["run_name"] / "weights" / "last.pt"
        use_resume = args.resume and last_ckpt.exists()
        model = YOLO(str(last_ckpt if use_resume else cfg["base_weights"]))
        model.add_callback("on_train_batch_end", _on_batch_end)
        model.add_callback("on_train_epoch_end", lambda _t: (gc.collect(), torch.cuda.empty_cache() if torch.cuda.is_available() else None))
        model.add_callback("on_fit_epoch_end", lambda _t: (gc.collect(), torch.cuda.empty_cache() if torch.cuda.is_available() else None))
        model.train(
            data=str(cfg["data_yaml"]),
            device="0" if torch.cuda.is_available() else "cpu",
            workers=0,
            amp=True,
            seed=42,
            project=str(RUNS_DIR),
            name=cfg["run_name"],
            exist_ok=True,
            resume=use_resume,
            save_period=-1,
            plots=(args.mode == "all"),
            verbose=False,
            **cfg["train_kwargs"],
        )
        if args.mode == "train_only":
            print("TRAIN_ONLY_COMPLETE:", str(RUNS_DIR / cfg["run_name"] / "weights" / "best.pt"), flush=True)
            return

    baseline = eval_test(cfg["active_best"], cfg["data_yaml"])
    print("BASELINE_TEST:", json.dumps(baseline), flush=True)

    cand_best = RUNS_DIR / cfg["run_name"] / "weights" / "best.pt"
    if not cand_best.exists():
        raise FileNotFoundError(f"Missing candidate weights at {cand_best}")

    candidate = eval_test(cand_best, cfg["data_yaml"])
    print("CANDIDATE_TEST:", json.dumps(candidate), flush=True)

    promoted = candidate["mAP50"] > baseline["mAP50"]
    if promoted:
        if not cfg["backup_best"].exists():
            shutil.copy2(cfg["active_best"], cfg["backup_best"])
        shutil.copy2(cand_best, cfg["active_best"])
        run_dir = RUNS_DIR / cfg["run_name"]
        target_dir = cfg["active_best"].parent
        for fname in ("results.csv", "results.png", "BoxF1_curve.png", "BoxPR_curve.png", "confusion_matrix.png", "confusion_matrix_normalized.png"):
            if (run_dir / fname).exists():
                shutil.copy2(run_dir / fname, target_dir / fname)
        # Generate updated test plots
        final_res = YOLO(str(cfg["active_best"])).val(
            data=str(cfg["data_yaml"]),
            split="test",
            imgsz=640,
            batch=8,
            workers=0,
            plots=True,
            project=str(RUNS_DIR),
            name=f"{cfg['run_name']}_final_test",
            exist_ok=True,
            verbose=False,
        )
        plot_src = RUNS_DIR / f"{cfg['run_name']}_final_test"
        for fname in ("BoxF1_curve.png", "BoxPR_curve.png", "confusion_matrix.png", "confusion_matrix_normalized.png"):
            if (plot_src / fname).exists():
                shutil.copy2(plot_src / fname, target_dir / f"test_{fname}")

    out = {
        "evaluated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "task": args.task,
        "baseline": baseline,
        "candidate": candidate,
        "promoted": promoted,
        "delta_mAP50": round(candidate["mAP50"] - baseline["mAP50"], 4),
        "delta_mAP50_95": round(candidate["mAP50_95"] - baseline["mAP50_95"], 4),
    }
    (RUNS_DIR / f"{args.task}_result.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("FINAL_RESULT:", json.dumps(out, indent=2), flush=True)


if __name__ == "__main__":
    main()
