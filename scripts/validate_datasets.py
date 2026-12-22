"""Dataset validation and leakage verification for CivicLens AI."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import yaml
from PIL import Image

from common import (
    CUSTOM_DIR,
    DATA_DIR,
    IMAGE_EXTENSIONS,
    METADATA_DIR,
    PROCESSED_DIR,
    PROJECT_ROOT,
    RAW_DIR,
    SYNTHETIC_DIR,
    VALIDATION_FILE,
    utc_now_iso,
    write_json,
)


REQUIRED_DIRS = [
    RAW_DIR / "road_damage",
    RAW_DIR / "garbage",
    RAW_DIR / "water_leakage",
    RAW_DIR / "complaints",
    PROCESSED_DIR / "road_damage",
    PROCESSED_DIR / "garbage",
    PROCESSED_DIR / "water_leakage",
    PROCESSED_DIR / "complaints",
    CUSTOM_DIR / "road_damage",
    CUSTOM_DIR / "garbage",
    CUSTOM_DIR / "water_leakage",
    CUSTOM_DIR / "complaints",
    SYNTHETIC_DIR / "complaints",
    METADATA_DIR,
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def validate_yolo_dataset(name: str, ds_dir: Path) -> dict[str, Any]:
    """Validate YOLO directory structure, labels, image readability, and split leakage."""
    yaml_path = ds_dir / "data.yaml"
    if not yaml_path.exists():
        return {"status": "missing", "passed": False, "reason": "data.yaml not found"}

    with yaml_path.open("r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    nc = int(cfg["nc"])
    errors: list[str] = []
    split_hashes: dict[str, set[str]] = {}
    split_stems: dict[str, set[str]] = {}
    counts: dict[str, dict[str, int]] = {}

    for split in ("train", "val", "test"):
        img_dir = ds_dir / split / "images"
        lbl_dir = ds_dir / split / "labels"
        if not img_dir.exists() or not lbl_dir.exists():
            errors.append(f"Missing {split}/images or {split}/labels")
            continue

        hashes: set[str] = set()
        stems: set[str] = set()
        img_count = 0
        box_count = 0

        for img_path in sorted(img_dir.iterdir()):
            if img_path.suffix.lower() not in IMAGE_EXTENSIONS:
                continue
            img_count += 1
            stems.add(img_path.stem)
            try:
                with Image.open(img_path) as im:
                    im.verify()
                hashes.add(sha256_file(img_path))
            except Exception as exc:
                errors.append(f"Corrupt image {img_path}: {exc}")
                continue

            lbl_path = lbl_dir / f"{img_path.stem}.txt"
            if not lbl_path.exists():
                errors.append(f"Missing label file for {img_path.name}")
                continue

            for lineno, line in enumerate(lbl_path.read_text(encoding="utf-8").splitlines(), 1):
                if not line.strip():
                    continue
                parts = line.split()
                if len(parts) != 5:
                    errors.append(f"Invalid YOLO label cols in {lbl_path.name}:{lineno}")
                    continue
                try:
                    cid = int(parts[0])
                    coords = [float(v) for v in parts[1:]]
                except ValueError:
                    errors.append(f"Non-numeric YOLO label in {lbl_path.name}:{lineno}")
                    continue
                if not (0 <= cid < nc):
                    errors.append(f"Out-of-range class id {cid} in {lbl_path.name}:{lineno}")
                if any(v < 0.0 or v > 1.0 for v in coords) or coords[2] <= 0.0 or coords[3] <= 0.0:
                    errors.append(f"Invalid bbox coords in {lbl_path.name}:{lineno}: {coords}")
                box_count += 1

        split_hashes[split] = hashes
        split_stems[split] = stems
        counts[split] = {"images": img_count, "boxes": box_count}

    # Check cross-split leakage (exact SHA-256 or filename stems)
    leakage_pairs = []
    split_names = list(split_hashes.keys())
    for i in range(len(split_names)):
        for j in range(i + 1, len(split_names)):
            s1, s2 = split_names[i], split_names[j]
            hash_overlap = split_hashes[s1] & split_hashes[s2]
            stem_overlap = split_stems[s1] & split_stems[s2]
            if hash_overlap:
                leakage_pairs.append(f"{s1}<->{s2}: {len(hash_overlap)} shared SHA-256 hashes")
            if stem_overlap:
                leakage_pairs.append(f"{s1}<->{s2}: {len(stem_overlap)} shared filenames")

    if leakage_pairs:
        errors.extend(leakage_pairs)

    passed = len(errors) == 0
    return {
        "status": "valid" if passed else "invalid",
        "passed": passed,
        "nc": nc,
        "counts": counts,
        "leakage_detected": bool(leakage_pairs),
        "error_count": len(errors),
        "errors_sample": errors[:20],
    }


def validate_complaints(ds_dir: Path) -> dict[str, Any]:
    """Validate processed NYC 311 complaint splits for schema integrity and zero leakage."""
    errors: list[str] = []
    split_keys: dict[str, set[str]] = {}
    counts: dict[str, int] = {}

    for split in ("train", "val", "test"):
        csv_path = ds_dir / f"{split}.csv"
        if not csv_path.exists():
            errors.append(f"Missing {csv_path.name}")
            continue
        df = pd.read_csv(csv_path, dtype={"unique_key": str})
        counts[split] = len(df)
        if df.empty:
            errors.append(f"{csv_path.name} is empty")
            continue
        for col in ("unique_key", "complaint_type", "civic_category", "is_synthetic"):
            if col not in df.columns:
                errors.append(f"Missing column '{col}' in {csv_path.name}")
        if df["unique_key"].isna().any() or df["complaint_type"].isna().any():
            errors.append(f"Null keys or labels in {csv_path.name}")
        if df["is_synthetic"].any():
            errors.append(f"Synthetic flag True found in real complaints {csv_path.name}")
        if df["unique_key"].duplicated().any():
            errors.append(f"Duplicate unique_key inside {csv_path.name}")
        split_keys[split] = set(df["unique_key"].astype(str))

    leakage = []
    names = list(split_keys.keys())
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            overlap = split_keys[names[i]] & split_keys[names[j]]
            if overlap:
                leakage.append(f"{names[i]}<->{names[j]}: {len(overlap)} shared unique_keys")
    if leakage:
        errors.extend(leakage)

    passed = len(errors) == 0
    return {
        "status": "valid" if passed else "invalid",
        "passed": passed,
        "counts": counts,
        "leakage_detected": bool(leakage),
        "error_count": len(errors),
        "errors_sample": errors[:20],
    }


def main() -> int:
    missing_dirs = [
        str(d.relative_to(PROJECT_ROOT)) for d in REQUIRED_DIRS if not d.exists()
    ]
    required_metadata = [
        METADATA_DIR / "dataset_sources.json",
        METADATA_DIR / "download_log.json",
        METADATA_DIR / "licenses.md",
    ]
    missing_meta = [
        str(p.relative_to(PROJECT_ROOT)) for p in required_metadata if not p.exists()
    ]

    report: dict[str, Any] = {
        "validated_at_utc": utc_now_iso(),
        "missing_directories": missing_dirs,
        "missing_metadata": missing_meta,
        "datasets": {
            "road_damage": validate_yolo_dataset("road_damage", PROCESSED_DIR / "road_damage"),
            "garbage": validate_yolo_dataset("garbage", PROCESSED_DIR / "garbage"),
            "water_leakage": validate_yolo_dataset("water_leakage", PROCESSED_DIR / "water_leakage"),
            "complaints": validate_complaints(PROCESSED_DIR / "complaints"),
        },
    }
    write_json(VALIDATION_FILE, report)

    print("=== Validation Summary ===")
    print(f"Missing directories: {len(missing_dirs)}")
    print(f"Missing metadata: {len(missing_meta)}")
    any_missing_or_failed = bool(missing_dirs or missing_meta)
    for key, res in report["datasets"].items():
        print(f"  [{key}] status={res['status']} passed={res['passed']}")
        if not res["passed"]:
            any_missing_or_failed = True
            for err in res.get("errors_sample", [])[:5]:
                print(f"    - {err}")

    return 1 if any_missing_or_failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
