"""Dataset extraction, inspection, YOLO conversion, deduplication, and leak-free splitting."""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml
from PIL import Image, ImageOps
from tqdm import tqdm

from common import (
    IMAGE_EXTENSIONS,
    PROCESSED_DIR,
    PROJECT_ROOT,
    RAW_DIR,
    STATS_FILE,
    dir_size_bytes,
    load_sources,
    read_json,
    utc_now_iso,
    write_json,
)

SPLIT_RATIOS = (0.70, 0.15, 0.15)  # train, val, test
RANDOM_SEED = 42

CIVIC_CATEGORY_MAP = {
    "Street Condition": "road_damage",
    "Sidewalk Condition": "road_damage",
    "Dirty Condition": "garbage_sanitation",
    "Illegal Dumping": "garbage_sanitation",
    "UNSANITARY CONDITION": "garbage_sanitation",
    "Missed Collection": "garbage_sanitation",
    "Water System": "water_leakage",
    "WATER LEAK": "water_leakage",
    "Sewer": "water_leakage",
    "Street Light Condition": "street_infrastructure",
    "Traffic Signal Condition": "street_infrastructure",
    "Damaged Tree": "street_infrastructure",
}


def compute_image_hashes(img_path: Path) -> tuple[bool, int, int, str | None, int | None, str | None]:
    """Validate image integrity and compute SHA-256 + 64-bit perceptual dHash.

    Returns (is_valid, width, height, sha256_hex, dhash_int, error_msg).
    """
    try:
        with Image.open(img_path) as im:
            im.verify()
        with Image.open(img_path) as im:
            im = ImageOps.exif_transpose(im)
            width, height = im.size
            if width <= 0 or height <= 0:
                return False, 0, 0, None, None, "Zero dimensions"
            gray = im.convert("L").resize((9, 8), Image.Resampling.BILINEAR)
            pixels = np.asarray(gray, dtype=np.int16)
            diff = pixels[:, 1:] > pixels[:, :-1]
            dhash = 0
            for bit in diff.flatten():
                dhash = (dhash << 1) | int(bit)

        h = hashlib.sha256()
        with img_path.open("rb") as f:
            while chunk := f.read(1024 * 1024):
                h.update(chunk)
        return True, width, height, h.hexdigest(), dhash, None
    except Exception as exc:
        return False, 0, 0, None, None, f"{type(exc).__name__}: {exc}"


def extract_zip_if_needed(zip_path: Path, extract_dir: Path) -> bool:
    """Extract zip archive cleanly if zip-specific marker file is absent."""
    marker = extract_dir / f".extracted_{zip_path.stem}.ok"
    if marker.exists():
        return False
    if not zip_path.exists():
        return False

    extract_dir.mkdir(parents=True, exist_ok=True)
    print(f"Extracting {zip_path.name} -> {extract_dir} ...")
    with zipfile.ZipFile(zip_path, "r") as zf:
        members = zf.infolist()
        for member in tqdm(members, desc=f"Extracting {zip_path.name}", unit="file"):
            zf.extract(member, extract_dir)
    marker.write_text(utc_now_iso(), encoding="utf-8")
    return True


def group_near_duplicates(records: list[dict[str, Any]], hamming_thresh: int = 4) -> list[list[dict[str, Any]]]:
    """Deduplicate exact SHA-256 hashes and cluster perceptual near-duplicates using bucketed dHash."""
    unique_records: list[dict[str, Any]] = []
    seen_sha: set[str] = set()
    exact_dups = 0

    for rec in records:
        if rec["sha256"] in seen_sha:
            exact_dups += 1
            continue
        seen_sha.add(rec["sha256"])
        unique_records.append(rec)

    # Union-Find over 4x16-bit bands of 64-bit dHash to avoid O(N^2) comparisons
    n = len(unique_records)
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    buckets: dict[tuple[int, int], list[int]] = defaultdict(list)
    for idx, rec in enumerate(unique_records):
        dh = rec["dhash"]
        for band in range(4):
            key = (band, (dh >> (band * 16)) & 0xFFFF)
            for other in buckets[key]:
                if (dh ^ unique_records[other]["dhash"]).bit_count() <= hamming_thresh:
                    union(idx, other)
            buckets[key].append(idx)

    clusters_map: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for idx, rec in enumerate(unique_records):
        rec["exact_duplicates_dropped"] = exact_dups
        clusters_map[find(idx)].append(rec)

    return list(clusters_map.values())


def assign_leak_free_splits(
    clusters: list[list[dict[str, Any]]],
    seed: int = RANDOM_SEED,
) -> dict[str, list[dict[str, Any]]]:
    """Assign entire duplicate/near-duplicate clusters to train/val/test stratified by primary class."""
    rng = np.random.default_rng(seed)
    by_class: dict[int, list[list[dict[str, Any]]]] = defaultdict(list)
    for cl in clusters:
        cls_counts = Counter()
        for item in cl:
            for ann in item["boxes"]:
                cls_counts[ann[0]] += 1
        primary = cls_counts.most_common(1)[0][0] if cls_counts else -1
        by_class[primary].append(cl)

    splits: dict[str, list[dict[str, Any]]] = {"train": [], "val": [], "test": []}
    for cls_id in sorted(by_class):
        cls_clusters = by_class[cls_id]
        order = rng.permutation(len(cls_clusters))
        cls_clusters = [cls_clusters[i] for i in order]

        n_total = len(cls_clusters)
        n_train = max(1, int(round(n_total * SPLIT_RATIOS[0]))) if n_total >= 3 else n_total
        n_val = int(round(n_total * SPLIT_RATIOS[1])) if n_total >= 3 else 0
        if n_train + n_val > n_total:
            n_val = max(0, n_total - n_train)
        n_test = n_total - n_train - n_val
        if n_total >= 3 and n_test == 0 and n_train > 1:
            n_train -= 1
            n_test = 1

        for cl in cls_clusters[:n_train]:
            splits["train"].extend(cl)
        for cl in cls_clusters[n_train : n_train + n_val]:
            splits["val"].extend(cl)
        for cl in cls_clusters[n_train + n_val :]:
            splits["test"].extend(cl)

    return splits


def write_yolo_split(
    out_dir: Path,
    splits: dict[str, list[dict[str, Any]]],
    class_names: list[str],
    dataset_name: str,
) -> dict[str, Any]:
    """Write standardized YOLO images/, labels/, classes.txt, and data.yaml."""
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    split_stats: dict[str, Any] = {}
    for split_name, items in splits.items():
        img_dir = out_dir / split_name / "images"
        lbl_dir = out_dir / split_name / "labels"
        img_dir.mkdir(parents=True, exist_ok=True)
        lbl_dir.mkdir(parents=True, exist_ok=True)

        class_counts: Counter[str] = Counter()
        total_boxes = 0
        for item in items:
            src_img = Path(item["src_path"])
            stem = item["out_stem"]
            ext = src_img.suffix.lower()
            dst_img = img_dir / f"{stem}{ext}"
            dst_lbl = lbl_dir / f"{stem}.txt"

            try:
                os.link(src_img, dst_img)
            except OSError:
                shutil.copy2(src_img, dst_img)
            lines = []
            for cls_id, xc, yc, w, h in item["boxes"]:
                lines.append(f"{cls_id} {xc:.6f} {yc:.6f} {w:.6f} {h:.6f}")
                class_counts[class_names[cls_id]] += 1
                total_boxes += 1
            dst_lbl.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")

        split_stats[split_name] = {
            "images": len(items),
            "annotations": total_boxes,
            "class_distribution": dict(sorted(class_counts.items())),
        }

    (out_dir / "classes.txt").write_text("\n".join(class_names) + "\n", encoding="utf-8")
    yaml_payload = {
        "path": str(out_dir.resolve()),
        "train": "train/images",
        "val": "val/images",
        "test": "test/images",
        "nc": len(class_names),
        "names": {i: name for i, name in enumerate(class_names)},
        "dataset": dataset_name,
    }
    with (out_dir / "data.yaml").open("w", encoding="utf-8") as f:
        yaml.safe_dump(yaml_payload, f, sort_keys=False, allow_unicode=True)

    return split_stats


def prepare_road_damage() -> dict[str, Any]:
    """Extract, inspect, convert PASCAL VOC XMLs -> YOLO, deduplicate, and split RDD2022."""
    raw_dir = RAW_DIR / "road_damage"
    out_dir = PROCESSED_DIR / "road_damage"

    for zname in ("RDD2022_released_through_CRDDC2022.zip", "RDD2022.zip"):
        zpath = raw_dir / zname
        if zpath.exists():
            extract_zip_if_needed(zpath, raw_dir)

    rdd_root = raw_dir / "RDD2022"
    if rdd_root.exists():
        for country_zip in sorted(rdd_root.glob("*.zip")):
            with zipfile.ZipFile(country_zip, "r") as zf:
                first_names = [n for n in zf.namelist()[:5] if n]
            has_country_prefix = any(
                n.startswith(f"{country_zip.stem}/") for n in first_names
            )
            target_dir = rdd_root if has_country_prefix else (rdd_root / country_zip.stem)
            extract_zip_if_needed(country_zip, target_dir)
    if not rdd_root.exists():
        return {"status": "not_downloaded", "reason": "No RDD2022 directory or zip found"}

    class_names = ["D00", "D10", "D20", "D40"]
    class_to_id = {c: i for i, c in enumerate(class_names)}
    ignored_labels: Counter[str] = Counter()
    corrupted_images: list[str] = []
    unlabeled_test_images = 0
    valid_records: list[dict[str, Any]] = []
    country_counts: Counter[str] = Counter()

    xml_files = sorted(rdd_root.glob("*/train/annotations/xmls/*.xml"))
    for cdir in sorted(p for p in rdd_root.iterdir() if p.is_dir()):
        test_img_dir = cdir / "test" / "images"
        if test_img_dir.exists():
            unlabeled_test_images += sum(
                1 for p in test_img_dir.iterdir() if p.suffix.lower() in IMAGE_EXTENSIONS
            )

    for xml_path in tqdm(xml_files, desc="Preparing RDD2022", unit="xml"):
        country = xml_path.parts[-5]
        img_dir = xml_path.parents[2] / "images"
        stem = xml_path.stem
        img_path = None
        for ext in (".jpg", ".jpeg", ".png"):
            cand = img_dir / f"{stem}{ext}"
            if cand.exists():
                img_path = cand
                break
        if img_path is None:
            continue

        ok, w, h, sha256, dhash, err = compute_image_hashes(img_path)
        if not ok:
            corrupted_images.append(f"{img_path}: {err}")
            continue

        tree = ET.parse(xml_path)
        root = tree.getroot()
        size_el = root.find("size")
        xml_w = int(float(size_el.findtext("width", str(w)))) if size_el is not None else w
        xml_h = int(float(size_el.findtext("height", str(h)))) if size_el is not None else h
        eff_w = xml_w if xml_w > 0 else w
        eff_h = xml_h if xml_h > 0 else h

        boxes: list[tuple[int, float, float, float, float]] = []
        for obj in root.findall("object"):
            label = (obj.findtext("name") or "").strip()
            if label not in class_to_id:
                ignored_labels[label] += 1
                continue
            bnd = obj.find("bndbox")
            if bnd is None:
                continue
            xmin = max(0.0, min(eff_w, float(bnd.findtext("xmin", "0"))))
            ymin = max(0.0, min(eff_h, float(bnd.findtext("ymin", "0"))))
            xmax = max(0.0, min(eff_w, float(bnd.findtext("xmax", "0"))))
            ymax = max(0.0, min(eff_h, float(bnd.findtext("ymax", "0"))))
            bw = xmax - xmin
            bh = ymax - ymin
            if bw <= 1.0 or bh <= 1.0:
                continue
            xc = ((xmin + xmax) / 2.0) / eff_w
            yc = ((ymin + ymax) / 2.0) / eff_h
            nw = bw / eff_w
            nh = bh / eff_h
            boxes.append((class_to_id[label], xc, yc, nw, nh))

        country_counts[country] += 1
        valid_records.append(
            {
                "src_path": str(img_path),
                "out_stem": f"{country}_{stem}",
                "sha256": sha256,
                "dhash": dhash,
                "boxes": boxes,
            }
        )

    if not valid_records:
        return {"status": "empty", "reason": "No valid labeled RDD2022 records found"}

    clusters = group_near_duplicates(valid_records)
    exact_dups = valid_records[0].get("exact_duplicates_dropped", 0)
    splits = assign_leak_free_splits(clusters)
    split_stats = write_yolo_split(out_dir, splits, class_names, "RDD2022")

    return {
        "status": "prepared",
        "original_format": "pascal_voc_xml",
        "processed_format": "yolo",
        "countries_included": dict(sorted(country_counts.items())),
        "total_labeled_images_scanned": len(valid_records),
        "corrupted_images_removed": len(corrupted_images),
        "exact_duplicates_removed": exact_dups,
        "near_duplicate_clusters": len(clusters),
        "unlabeled_challenge_test_images_preserved_in_raw": unlabeled_test_images,
        "ignored_extra_labels": dict(ignored_labels),
        "classes": class_names,
        "splits": split_stats,
        "raw_size_bytes": dir_size_bytes(raw_dir),
        "processed_size_bytes": dir_size_bytes(out_dir),
    }


def prepare_garbage() -> dict[str, Any]:
    """Extract TACO.zip, convert COCO JSON -> YOLO, check EXIF/corruption/duplicates, and split."""
    raw_dir = RAW_DIR / "garbage"
    out_dir = PROCESSED_DIR / "garbage"
    extract_dir = raw_dir / "extracted"
    zip_path = raw_dir / "TACO.zip"

    if zip_path.exists():
        extract_zip_if_needed(zip_path, extract_dir)

    ann_candidates = list(raw_dir.rglob("annotations.json"))
    if not ann_candidates:
        return {"status": "not_downloaded", "reason": "TACO annotations.json not found"}

    ann_path = ann_candidates[0]
    data_root = ann_path.parent
    coco = read_json(ann_path)

    categories = sorted(coco.get("categories", []), key=lambda c: c["id"])
    cat_id_to_yolo = {c["id"]: idx for idx, c in enumerate(categories)}
    class_names = [c["name"] for c in categories]
    supercategory_map = {c["name"]: c.get("supercategory", "Unknown") for c in categories}

    anns_by_image: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for ann in coco.get("annotations", []):
        anns_by_image[ann["image_id"]].append(ann)

    corrupted_images: list[str] = []
    missing_images: list[str] = []
    valid_records: list[dict[str, Any]] = []

    for img_info in tqdm(coco.get("images", []), desc="Preparing TACO", unit="img"):
        rel_name = img_info["file_name"]
        img_path = data_root / rel_name
        if not img_path.exists():
            missing_images.append(rel_name)
            continue

        ok, w, h, sha256, dhash, err = compute_image_hashes(img_path)
        if not ok:
            corrupted_images.append(f"{rel_name}: {err}")
            continue

        boxes: list[tuple[int, float, float, float, float]] = []
        for ann in anns_by_image.get(img_info["id"], []):
            cat_id = ann.get("category_id")
            if cat_id not in cat_id_to_yolo:
                continue
            bx, by, bw, bh = [float(v) for v in ann.get("bbox", [0, 0, 0, 0])]
            if bw <= 1.0 or bh <= 1.0:
                continue
            # Use post-EXIF image dimensions (w, h) or scale if raw metadata differs
            meta_w = float(img_info.get("width") or w)
            meta_h = float(img_info.get("height") or h)
            # If orientation was transposed by EXIF, meta_w/h may still reflect oriented size;
            # clamp safely within [0, 1]
            xc = max(0.0, min(1.0, (bx + bw / 2.0) / meta_w))
            yc = max(0.0, min(1.0, (by + bh / 2.0) / meta_h))
            nw = max(0.0, min(1.0, bw / meta_w))
            nh = max(0.0, min(1.0, bh / meta_h))
            if nw <= 0.0 or nh <= 0.0:
                continue
            boxes.append((cat_id_to_yolo[cat_id], xc, yc, nw, nh))

        safe_stem = rel_name.replace("/", "_").replace("\\", "_")
        safe_stem = Path(safe_stem).stem + f"_id{img_info['id']}"
        valid_records.append(
            {
                "src_path": str(img_path),
                "out_stem": safe_stem,
                "sha256": sha256,
                "dhash": dhash,
                "boxes": boxes,
            }
        )

    if not valid_records:
        return {"status": "empty", "reason": "No valid TACO images found"}

    clusters = group_near_duplicates(valid_records)
    exact_dups = valid_records[0].get("exact_duplicates_dropped", 0)
    splits = assign_leak_free_splits(clusters)
    split_stats = write_yolo_split(out_dir, splits, class_names, "TACO")
    write_json(out_dir / "supercategory_map.json", supercategory_map)

    return {
        "status": "prepared",
        "original_format": "coco_json",
        "processed_format": "yolo",
        "total_images_in_annotations": len(coco.get("images", [])),
        "missing_images": len(missing_images),
        "corrupted_images_removed": len(corrupted_images),
        "exact_duplicates_removed": exact_dups,
        "near_duplicate_clusters": len(clusters),
        "num_classes": len(class_names),
        "classes": class_names,
        "splits": split_stats,
        "raw_size_bytes": dir_size_bytes(raw_dir),
        "processed_size_bytes": dir_size_bytes(out_dir),
    }


def prepare_water_leakage() -> dict[str, Any]:
    """Validate/normalize Roboflow YOLOv8 water leakage dataset with leak-free re-split."""
    raw_dir = RAW_DIR / "water_leakage"
    out_dir = PROCESSED_DIR / "water_leakage"
    yaml_path = raw_dir / "data.yaml"
    if not yaml_path.exists():
        return {
            "status": "not_downloaded",
            "reason": "Roboflow water_leakage dataset not downloaded (API key required)",
        }

    with yaml_path.open("r", encoding="utf-8") as f:
        rf_yaml = yaml.safe_load(f)
    names_raw = rf_yaml.get("names", [])
    if isinstance(names_raw, dict):
        class_names = [names_raw[k] for k in sorted(names_raw)]
    else:
        class_names = list(names_raw)

    corrupted_images: list[str] = []
    valid_records: list[dict[str, Any]] = []

    for split_folder in ("train", "valid", "val", "test"):
        img_dir = raw_dir / split_folder / "images"
        lbl_dir = raw_dir / split_folder / "labels"
        if not img_dir.exists():
            continue
        for img_path in sorted(img_dir.iterdir()):
            if img_path.suffix.lower() not in IMAGE_EXTENSIONS:
                continue
            ok, _, _, sha256, dhash, err = compute_image_hashes(img_path)
            if not ok:
                corrupted_images.append(f"{img_path.name}: {err}")
                continue
            lbl_path = lbl_dir / f"{img_path.stem}.txt"
            boxes: list[tuple[int, float, float, float, float]] = []
            if lbl_path.exists():
                for line in lbl_path.read_text(encoding="utf-8").splitlines():
                    parts = line.strip().split()
                    if len(parts) < 5:
                        continue
                    cls_id = int(float(parts[0]))
                    xc, yc, bw, bh = [float(v) for v in parts[1:5]]
                    cx1 = max(0.0, min(1.0, xc - bw / 2.0))
                    cy1 = max(0.0, min(1.0, yc - bh / 2.0))
                    cx2 = max(0.0, min(1.0, xc + bw / 2.0))
                    cy2 = max(0.0, min(1.0, yc + bh / 2.0))
                    nw = cx2 - cx1
                    nh = cy2 - cy1
                    if 0 <= cls_id < len(class_names) and nw > 0 and nh > 0:
                        boxes.append((cls_id, (cx1 + cx2) / 2.0, (cy1 + cy2) / 2.0, nw, nh))
            valid_records.append(
                {
                    "src_path": str(img_path),
                    "out_stem": f"{split_folder}_{img_path.stem}",
                    "sha256": sha256,
                    "dhash": dhash,
                    "boxes": boxes,
                }
            )

    if not valid_records:
        return {"status": "empty", "reason": "No valid images in water_leakage"}

    clusters = group_near_duplicates(valid_records)
    exact_dups = valid_records[0].get("exact_duplicates_dropped", 0)
    splits = assign_leak_free_splits(clusters)
    split_stats = write_yolo_split(out_dir, splits, class_names, "WaterLeakage")

    return {
        "status": "prepared",
        "original_format": "yolov8",
        "processed_format": "yolo",
        "total_images_scanned": len(valid_records),
        "corrupted_images_removed": len(corrupted_images),
        "exact_duplicates_removed": exact_dups,
        "near_duplicate_clusters": len(clusters),
        "classes": class_names,
        "splits": split_stats,
        "raw_size_bytes": dir_size_bytes(raw_dir),
        "processed_size_bytes": dir_size_bytes(out_dir),
    }


def prepare_complaints() -> dict[str, Any]:
    """Clean, deduplicate, map civic categories, and stratify-split NYC 311 complaints."""
    raw_dir = RAW_DIR / "complaints"
    out_dir = PROCESSED_DIR / "complaints"
    csv_path = raw_dir / "nyc_311_raw.csv"
    if not csv_path.exists():
        return {"status": "not_downloaded", "reason": "nyc_311_raw.csv not found"}

    df = pd.read_csv(csv_path, dtype={"unique_key": str, "incident_zip": str})
    raw_count = len(df)
    df = df.dropna(subset=["unique_key", "complaint_type"]).copy()
    df["unique_key"] = df["unique_key"].str.strip()
    df = df.drop_duplicates(subset=["unique_key"], keep="first")

    # Also drop exact content duplicates (same created_date + complaint_type + descriptor + address)
    dedup_cols = [c for c in ("created_date", "complaint_type", "descriptor", "incident_address") if c in df.columns]
    before_content_dedup = len(df)
    if dedup_cols:
        df = df.drop_duplicates(subset=dedup_cols, keep="first")
    content_dups_removed = before_content_dedup - len(df)

    df["civic_category"] = df["complaint_type"].map(CIVIC_CATEGORY_MAP).fillna("other_civic")
    df["is_synthetic"] = False
    df["data_source"] = "nyc_311_official_socrata_api"

    # Stratified split 70/15/15 without sklearn dependency issues on rare classes
    rng = np.random.default_rng(RANDOM_SEED)
    train_parts, val_parts, test_parts = [], [], []
    for _, grp in df.groupby("complaint_type", sort=True):
        idx = rng.permutation(len(grp))
        grp_shuf = grp.iloc[idx]
        n = len(grp_shuf)
        n_train = max(1, int(round(n * SPLIT_RATIOS[0]))) if n >= 3 else n
        n_val = int(round(n * SPLIT_RATIOS[1])) if n >= 3 else 0
        if n_train + n_val > n:
            n_val = max(0, n - n_train)
        train_parts.append(grp_shuf.iloc[:n_train])
        val_parts.append(grp_shuf.iloc[n_train : n_train + n_val])
        test_parts.append(grp_shuf.iloc[n_train + n_val :])

    out_dir.mkdir(parents=True, exist_ok=True)
    splits_df = {
        "train": pd.concat(train_parts, ignore_index=True),
        "val": pd.concat(val_parts, ignore_index=True),
        "test": pd.concat(test_parts, ignore_index=True),
    }

    split_stats = {}
    for sname, sdf in splits_df.items():
        sdf.to_csv(out_dir / f"{sname}.csv", index=False, encoding="utf-8")
        sdf.to_json(out_dir / f"{sname}.jsonl", orient="records", lines=True, force_ascii=False)
        split_stats[sname] = {
            "records": len(sdf),
            "complaint_types": sdf["complaint_type"].value_counts().to_dict(),
            "civic_categories": sdf["civic_category"].value_counts().to_dict(),
        }

    return {
        "status": "prepared",
        "original_format": "socrata_json_csv",
        "processed_format": "csv_and_jsonl",
        "raw_records": raw_count,
        "unique_records_kept": len(df),
        "duplicates_removed": (raw_count - before_content_dedup) + content_dups_removed,
        "complaint_type_distribution": df["complaint_type"].value_counts().to_dict(),
        "civic_category_distribution": df["civic_category"].value_counts().to_dict(),
        "splits": split_stats,
        "raw_size_bytes": dir_size_bytes(raw_dir),
        "processed_size_bytes": dir_size_bytes(out_dir),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="CivicLens AI dataset preparation")
    parser.add_argument(
        "--datasets",
        nargs="+",
        default=["all"],
        choices=["all", "road_damage", "garbage", "water_leakage", "complaints"],
        help="Datasets to prepare (default: all)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    selected = (
        ["road_damage", "garbage", "water_leakage", "complaints"]
        if "all" in args.datasets
        else args.datasets
    )

    stats = read_json(STATS_FILE, {"generated_at_utc": None, "datasets": {}})
    stats["generated_at_utc"] = utc_now_iso()
    stats["sources_metadata"] = load_sources()

    for key in selected:
        print(f"\n=== Preparing [{key}] ===")
        if key == "road_damage":
            res = prepare_road_damage()
        elif key == "garbage":
            res = prepare_garbage()
        elif key == "water_leakage":
            res = prepare_water_leakage()
        elif key == "complaints":
            res = prepare_complaints()
        else:
            raise ValueError(f"Unknown dataset: {key}")

        stats.setdefault("datasets", {})[key] = res
        print(f"[{key}] status = {res['status']}")

    write_json(STATS_FILE, stats)
    print(f"\nSaved dataset statistics to {STATS_FILE.relative_to(PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
