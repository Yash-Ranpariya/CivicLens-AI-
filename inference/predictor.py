"""Prediction API preparation module for CivicLens AI civic issue detection.

Loads trained YOLO models from models/<task>/best.pt, validates uploaded images
safely, supports single or multi-model inference, and returns structured JSON detections.
"""

from __future__ import annotations

import io
import math
import os
import threading
import time
from pathlib import Path
from typing import Any

import numpy as np
import torch
from PIL import Image, ImageOps
from PIL.ExifTags import GPSTAGS, TAGS

PROJECT_ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("YOLO_CONFIG_DIR", str(PROJECT_ROOT / ".ultralytics"))
os.environ.setdefault("YOLO_AUTOINSTALL", "false")

from ultralytics import YOLO  # noqa: E402

DEFAULT_MODEL_PATHS: dict[str, Path] = {
    "pothole": PROJECT_ROOT / "models" / "pothole" / "best.pt",
    "garbage": PROJECT_ROOT / "models" / "garbage" / "best.pt",
    "water_leakage": PROJECT_ROOT / "models" / "water_leakage" / "best.pt",
}


class CivicLensPredictor:
    """Thread-safe inference wrapper for CivicLens AI vision models."""

    def __init__(
        self,
        model_paths: dict[str, Path] | None = None,
        device: str | None = None,
        default_conf: float = 0.25,
        default_iou: float = 0.45,
    ) -> None:
        self.model_paths = model_paths or dict(DEFAULT_MODEL_PATHS)
        self.device = device or ("0" if torch.cuda.is_available() else "cpu")
        self.default_conf = float(default_conf)
        self.default_iou = float(default_iou)
        self.models: dict[str, YOLO] = {}
        self._locks: dict[str, threading.RLock] = {}
        self.unavailable_models: dict[str, str] = {}
        self._load_available_models()

    def _load_available_models(self) -> None:
        """Load every trained model checkpoint present on disk without failing on missing ones."""
        for task, path in self.model_paths.items():
            resolved = Path(path)
            if not resolved.exists() or resolved.stat().st_size == 0:
                self.unavailable_models[task] = (
                    f"Model weights not found at {resolved} (training pending READY dataset)"
                )
                continue
            try:
                self.models[task] = YOLO(str(resolved))
                self._locks[task] = threading.RLock()
            except Exception as exc:
                self.unavailable_models[task] = f"Failed to load {resolved}: {exc}"

    def model_status(self) -> dict[str, Any]:
        """Return loaded vs unavailable model inventory."""
        return {
            "device": self.device,
            "loaded_models": {
                task: {
                    "path": str(self.model_paths[task]),
                    "size_bytes": Path(self.model_paths[task]).stat().st_size,
                    "classes": list(model.names.values()),
                }
                for task, model in self.models.items()
            },
            "unavailable_models": dict(self.unavailable_models),
        }

    @staticmethod
    def _dms_to_decimal(dms: Any, ref: str | None) -> float | None:
        """Convert EXIF DMS rational tuple to signed decimal degrees."""
        if not isinstance(dms, (tuple, list)) or len(dms) != 3:
            return None
        try:
            vals: list[float] = []
            for part in dms:
                vals.append(float(part[0]) / float(part[1]) if isinstance(part, tuple) else float(part))
            deg, mins, secs = vals
            if any(not math.isfinite(v) for v in (deg, mins, secs)):
                return None
            decimal = deg + mins / 60.0 + secs / 3600.0
            if str(ref or "").strip().upper() in ("S", "W"):
                decimal = -abs(decimal)
            return round(decimal, 6)
        except Exception:
            return None

    @classmethod
    def _extract_exif_gps(
        cls,
        image_input: str | Path | bytes | bytearray | Image.Image | np.ndarray,
    ) -> dict[str, float] | None:
        """Safely extract real GPS coordinates from image EXIF metadata if embedded."""
        try:
            im: Image.Image | None = None
            should_close = False
            if isinstance(image_input, (str, Path)):
                im = Image.open(image_input)
                should_close = True
            elif isinstance(image_input, (bytes, bytearray)):
                im = Image.open(io.BytesIO(image_input))
                should_close = True
            elif isinstance(image_input, Image.Image):
                im = image_input
            else:
                return None

            try:
                exif = im.getexif()
                if not exif:
                    return None
                gps_tag_id = next((k for k, v in TAGS.items() if v == "GPSInfo"), None)
                if gps_tag_id is None:
                    return None
                raw_gps = exif.get_ifd(gps_tag_id) if hasattr(exif, "get_ifd") else exif.get(gps_tag_id)
                if not isinstance(raw_gps, dict) or not raw_gps:
                    return None
                gps_named = {GPSTAGS.get(k, k): v for k, v in raw_gps.items()}
                lat = cls._dms_to_decimal(gps_named.get("GPSLatitude"), gps_named.get("GPSLatitudeRef"))
                lng = cls._dms_to_decimal(gps_named.get("GPSLongitude"), gps_named.get("GPSLongitudeRef"))
                if lat is None or lng is None:
                    return None
                if not (-90.0 <= lat <= 90.0 and -180.0 <= lng <= 180.0):
                    return None
                if lat == 0.0 and lng == 0.0:
                    return None
                return {"latitude": lat, "longitude": lng}
            finally:
                if should_close and im is not None:
                    im.close()
        except Exception:
            return None

    @staticmethod
    def _decode_image(
        image_input: str | Path | bytes | bytearray | Image.Image | np.ndarray,
    ) -> tuple[Image.Image | None, str | None]:
        """Safely validate and decode an uploaded image into an RGB PIL Image."""
        try:
            if isinstance(image_input, (str, Path)):
                p = Path(image_input)
                if not p.exists() or not p.is_file():
                    return None, f"Image file not found: {p}"
                if p.stat().st_size == 0:
                    return None, f"Empty image file: {p}"
                with Image.open(p) as im:
                    im.verify()
                with Image.open(p) as im:
                    rgb = ImageOps.exif_transpose(im).convert("RGB")
            elif isinstance(image_input, (bytes, bytearray)):
                if len(image_input) == 0:
                    return None, "Empty image byte payload"
                buf = io.BytesIO(image_input)
                with Image.open(buf) as im:
                    im.verify()
                buf.seek(0)
                with Image.open(buf) as im:
                    rgb = ImageOps.exif_transpose(im).convert("RGB")
            elif isinstance(image_input, Image.Image):
                rgb = ImageOps.exif_transpose(image_input).convert("RGB")
            elif isinstance(image_input, np.ndarray):
                if image_input.ndim not in (2, 3) or image_input.size == 0:
                    return None, "Invalid numpy image array shape"
                rgb = Image.fromarray(image_input).convert("RGB")
            else:
                return None, f"Unsupported image input type: {type(image_input).__name__}"

            if rgb.width <= 0 or rgb.height <= 0:
                return None, "Image has zero width or height"
            return rgb, None
        except Exception as exc:
            return None, f"Invalid or corrupted image ({type(exc).__name__}: {exc})"

    def predict(
        self,
        image_input: str | Path | bytes | bytearray | Image.Image | np.ndarray,
        tasks: list[str] | None = None,
        conf: float | None = None,
        iou: float | None = None,
    ) -> dict[str, Any]:
        """Run detection on an uploaded image across requested or all loaded tasks."""
        started = time.perf_counter()
        pil_img, err = self._decode_image(image_input)
        if err is not None or pil_img is None:
            return {
                "ok": False,
                "error": err,
                "image_size": None,
                "detections": [],
                "skipped_tasks": {},
            }

        exif_gps = self._extract_exif_gps(image_input)
        target_tasks = tasks or list(self.model_paths.keys())
        conf_thresh = self.default_conf if conf is None else float(conf)
        iou_thresh = self.default_iou if iou is None else float(iou)

        detections: list[dict[str, Any]] = []
        skipped_tasks: dict[str, str] = {}

        for task in target_tasks:
            if task not in self.models:
                skipped_tasks[task] = self.unavailable_models.get(
                    task, f"Unknown task '{task}'"
                )
                continue

            model = self.models[task]
            lock = self._locks.setdefault(task, threading.RLock())
            with lock:
                results = model.predict(
                    source=pil_img,
                    conf=conf_thresh,
                    iou=iou_thresh,
                    device=self.device,
                    verbose=False,
                )
            for res in results:
                if res.boxes is None:
                    continue
                xyxy_list = res.boxes.xyxy.cpu().tolist()
                xywhn_list = res.boxes.xywhn.cpu().tolist()
                confs = res.boxes.conf.cpu().tolist()
                clss = res.boxes.cls.cpu().tolist()
                for xyxy, xywhn, score, cls_id in zip(
                    xyxy_list, xywhn_list, confs, clss
                ):
                    cid = int(cls_id)
                    detections.append(
                        {
                            "task": task,
                            "class_id": cid,
                            "class_name": model.names[cid],
                            "confidence": round(float(score), 4),
                            "bbox_xyxy": [round(float(v), 2) for v in xyxy],
                            "bbox_xywh_norm": [round(float(v), 6) for v in xywhn],
                        }
                    )

        detections.sort(key=lambda d: d["confidence"], reverse=True)
        inference_ms = round((time.perf_counter() - started) * 1000.0, 2)
        return {
            "ok": True,
            "error": None,
            "image_size": {"width": pil_img.width, "height": pil_img.height},
            "detection_count": len(detections),
            "detections": detections,
            "skipped_tasks": skipped_tasks,
            "inference_ms": inference_ms,
            "exif_gps": exif_gps,
        }


if __name__ == "__main__":
    import argparse
    import json

    parser = argparse.ArgumentParser(description="CivicLens AI image inference CLI")
    parser.add_argument("--image", required=True, help="Path to input image")
    parser.add_argument("--conf", type=float, default=0.25)
    parser.add_argument("--tasks", nargs="+", default=None)
    args = parser.parse_args()

    predictor = CivicLensPredictor(default_conf=args.conf)
    output = predictor.predict(args.image, tasks=args.tasks)
    print(json.dumps(output, indent=2))
