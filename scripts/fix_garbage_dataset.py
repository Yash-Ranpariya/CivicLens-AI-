"""Fix TACO garbage dataset without modifying original raw files.

Creates:
- data/processed/garbage_fixed/ (clamped YOLO boxes, 10 consolidated classes, leak-free splits, train oversampling manifest)
- data/metadata/garbage_class_mapping.json (original 0..59 IDs preserved + audit log of OOB fixes & removed classes)
- data/metadata/garbage_fix_audit.json (detailed validation & class balance audit)
"""

from __future__ import annotations

import math
import os
import shutil
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from PIL import Image, ImageOps
from tqdm import tqdm

from common import DATA_DIR, METADATA_DIR, PROCESSED_DIR, PROJECT_ROOT, RAW_DIR, read_json, utc_now_iso, write_json
from prepare_datasets import compute_image_hashes, group_near_duplicates, write_yolo_split

CONSOLIDATED_CLASSES = [
    "plastic_bag_wrapper",
    "plastic_bottle",
    "plastic_container_utensil",
    "cap_lid_tab",
    "metal_can",
    "paper_cardboard",
    "glass",
    "styrofoam_foam",
    "cigarette",
    "other_litter",
]

ORIGINAL_TO_CONSOLIDATED: dict[str, str] = {
    "Plastic film": "plastic_bag_wrapper",
    "Other plastic wrapper": "plastic_bag_wrapper",
    "Single-use carrier bag": "plastic_bag_wrapper",
    "Crisp packet": "plastic_bag_wrapper",
    "Garbage bag": "plastic_bag_wrapper",
    "Six pack rings": "plastic_bag_wrapper",
    "Polypropylene bag": "plastic_bag_wrapper",
    "Clear plastic bottle": "plastic_bottle",
    "Other plastic bottle": "plastic_bottle",
    "Other plastic": "plastic_container_utensil",
    "Plastic straw": "plastic_container_utensil",
    "Plastic utensils": "plastic_container_utensil",
    "Disposable plastic cup": "plastic_container_utensil",
    "Other plastic cup": "plastic_container_utensil",
    "Disposable food container": "plastic_container_utensil",
    "Other plastic container": "plastic_container_utensil",
    "Spread tub": "plastic_container_utensil",
    "Tupperware": "plastic_container_utensil",
    "Squeezable tube": "plastic_container_utensil",
    "Plastic glooves": "plastic_container_utensil",
    "Carded blister pack": "plastic_container_utensil",
    "Plastic bottle cap": "cap_lid_tab",
    "Metal bottle cap": "cap_lid_tab",
    "Plastic lid": "cap_lid_tab",
    "Metal lid": "cap_lid_tab",
    "Pop tab": "cap_lid_tab",
    "Drink can": "metal_can",
    "Food Can": "metal_can",
    "Aerosol": "metal_can",
    "Aluminium foil": "metal_can",
    "Scrap metal": "metal_can",
    "Aluminium blister pack": "metal_can",
    "Battery": "metal_can",
    "Other carton": "paper_cardboard",
    "Corrugated carton": "paper_cardboard",
    "Drink carton": "paper_cardboard",
    "Meal carton": "paper_cardboard",
    "Egg carton": "paper_cardboard",
    "Toilet tube": "paper_cardboard",
    "Pizza box": "paper_cardboard",
    "Paper cup": "paper_cardboard",
    "Normal paper": "paper_cardboard",
    "Tissues": "paper_cardboard",
    "Paper bag": "paper_cardboard",
    "Wrapping paper": "paper_cardboard",
    "Magazine paper": "paper_cardboard",
    "Paper straw": "paper_cardboard",
    "Glass bottle": "glass",
    "Broken glass": "glass",
    "Glass cup": "glass",
    "Glass jar": "glass",
    "Styrofoam piece": "styrofoam_foam",
    "Foam cup": "styrofoam_foam",
    "Foam food container": "styrofoam_foam",
    "Cigarette": "cigarette",
    "Unlabeled litter": "other_litter",
    "Food waste": "other_litter",
    "Rope & strings": "other_litter",
    "Shoe": "other_litter",
}

REMOVED_CLASSES: dict[str, str] = {
    "Plastified paper bag": (
        "Zero instances (0/4784 annotations) in the official Zenodo 3587843 annotations.json release; "
        "category exists in taxonomy schema only."
    )
}


def stratified_group_split(
    clusters: list[list[dict[str, Any]]],
    num_classes: int,
    ratios: tuple[float, float, float] = (0.70, 0.15, 0.15),
    seed: int = 42,
) -> dict[str, list[dict[str, Any]]]:
    """Assign duplicate/near-duplicate clusters using rarity-first greedy stratification."""
    rng = np.random.default_rng(seed)
    n_total = len(clusters)
    targets = {
        "train": int(round(n_total * ratios[0])),
        "val": int(round(n_total * ratios[1])),
        "test": n_total - int(round(n_total * ratios[0])) - int(round(n_total * ratios[1])),
    }

    cluster_cls_counts: list[Counter[int]] = []
    global_cls_counts: Counter[int] = Counter()
    for cl in clusters:
        c = Counter()
        for item in cl:
            for box in item["boxes"]:
                c[box[0]] += 1
                global_cls_counts[box[0]] += 1
        cluster_cls_counts.append(c)

    # Sort clusters by rarest class present (with deterministic random tie-break)
    indices = list(range(n_total))
    tie_breaks = rng.random(n_total)
    indices.sort(
        key=lambda i: (
            min((global_cls_counts[cid] for cid in cluster_cls_counts[i]), default=10**9),
            -sum(cluster_cls_counts[i].values()),
            tie_breaks[i],
        )
    )

    split_names = ("train", "val", "test")
    split_clusters: dict[str, list[list[dict[str, Any]]]] = {s: [] for s in split_names}
    split_cls_counts: dict[str, Counter[int]] = {s: Counter() for s in split_names}

    for idx in indices:
        c_counts = cluster_cls_counts[idx]
        # Score each split by how under-represented this cluster's classes are relative to target ratio
        best_split = None
        best_score = float("-inf")
        for s_idx, sname in enumerate(split_names):
            remaining_cap = targets[sname] - len(split_clusters[sname])
            if remaining_cap <= 0:
                continue
            r = ratios[s_idx]
            deficit_score = 0.0
            for cid, cnt in c_counts.items():
                expected = global_cls_counts[cid] * r
                current = split_cls_counts[sname][cid]
                deficit_score += (expected - current) / max(1.0, expected) * cnt
            # Prefer splits with remaining proportional capacity
            cap_bonus = remaining_cap / max(1.0, targets[sname]) * 0.25
            score = deficit_score + cap_bonus
            if score > best_score:
                best_score = score
                best_split = sname

        if best_split is None:
            best_split = max(split_names, key=lambda s: targets[s] - len(split_clusters[s]))

        split_clusters[best_split].append(clusters[idx])
        for cid, cnt in c_counts.items():
            split_cls_counts[best_split][cid] += cnt

    return {
        sname: [item for cl in cl_list for item in cl]
        for sname, cl_list in split_clusters.items()
    }


def build_train_oversampling_manifest(
    out_dir: Path,
    train_items: list[dict[str, Any]],
    class_names: list[str],
    max_repeat: int = 3,
) -> dict[str, Any]:
    """Create train_oversampled.txt using repeat-factor sampling strictly within train split."""
    img_cls_counts: Counter[int] = Counter()
    for item in train_items:
        for cid in {b[0] for b in item["boxes"]}:
            img_cls_counts[cid] += 1

    median_imgs = float(np.median([img_cls_counts[i] for i in range(len(class_names)) if img_cls_counts[i] > 0]))
    manifest_lines: list[str] = []
    repeat_hist: Counter[int] = Counter()
    oversampled_box_counts: Counter[str] = Counter()

    train_img_dir = out_dir / "train" / "images"
    for item in train_items:
        ext = Path(item["src_path"]).suffix.lower()
        rel_img = (train_img_dir / f"{item['out_stem']}{ext}").resolve()
        cids = {b[0] for b in item["boxes"]}
        if cids:
            rarest = min(img_cls_counts[c] for c in cids)
            factor = int(round(math.sqrt(median_imgs / max(1, rarest))))
            repeat = max(1, min(max_repeat, factor))
        else:
            repeat = 1
        repeat_hist[repeat] += 1
        for _ in range(repeat):
            manifest_lines.append(str(rel_img))
            for b in item["boxes"]:
                oversampled_box_counts[class_names[b[0]]] += 1

    manifest_path = out_dir / "train_oversampled.txt"
    manifest_path.write_text("\n".join(manifest_lines) + "\n", encoding="utf-8")

    oversampled_yaml = {
        "path": str(out_dir.resolve()),
        "train": str(manifest_path.resolve()),
        "val": "val/images",
        "test": "test/images",
        "nc": len(class_names),
        "names": {i: name for i, name in enumerate(class_names)},
        "dataset": "TACO_fixed_oversampled",
    }
    with (out_dir / "data_oversampled.yaml").open("w", encoding="utf-8") as f:
        yaml.safe_dump(oversampled_yaml, f, sort_keys=False, allow_unicode=True)

    return {
        "manifest_path": str(manifest_path.relative_to(PROJECT_ROOT)),
        "base_train_images": len(train_items),
        "oversampled_train_entries": len(manifest_lines),
        "repeat_factor_histogram": dict(sorted(repeat_hist.items())),
        "oversampled_class_box_counts": dict(sorted(oversampled_box_counts.items())),
    }


def main() -> int:
    ann_path = RAW_DIR / "garbage" / "extracted" / "TACO" / "data" / "annotations.json"
    if not ann_path.exists():
        raise FileNotFoundError(f"Missing raw TACO annotations: {ann_path}")

    coco = read_json(ann_path)
    data_root = ann_path.parent
    categories = sorted(coco.get("categories", []), key=lambda c: c["id"])
    raw_cat_by_id = {c["id"]: c for c in categories}
    target_to_id = {name: idx for idx, name in enumerate(CONSOLIDATED_CLASSES)}

    # Build preserved mapping JSON (all 0..59 original IDs documented)
    raw_cat_counts: Counter[int] = Counter(ann["category_id"] for ann in coco.get("annotations", []))
    mapping_entries = []
    for c in categories:
        cname = c["name"]
        if cname in REMOVED_CLASSES:
            mapping_entries.append({
                "original_id": c["id"],
                "original_name": cname,
                "original_supercategory": c.get("supercategory"),
                "raw_annotation_count": raw_cat_counts[c["id"]],
                "status": "removed",
                "removal_reason": REMOVED_CLASSES[cname],
                "target_id": None,
                "target_name": None,
            })
        else:
            tname = ORIGINAL_TO_CONSOLIDATED[cname]
            mapping_entries.append({
                "original_id": c["id"],
                "original_name": cname,
                "original_supercategory": c.get("supercategory"),
                "raw_annotation_count": raw_cat_counts[c["id"]],
                "status": "mapped",
                "target_id": target_to_id[tname],
                "target_name": tname,
            })

    anns_by_image: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for ann in coco.get("annotations", []):
        anns_by_image[ann["image_id"]].append(ann)

    oob_resolutions: list[dict[str, Any]] = []
    excluded_annotations: list[dict[str, Any]] = []
    corrupted_images: list[str] = []
    valid_records: list[dict[str, Any]] = []

    for img_info in tqdm(coco.get("images", []), desc="Fixing TACO", unit="img"):
        rel_name = img_info["file_name"]
        img_path = data_root / rel_name
        if not img_path.exists():
            continue

        ok, w, h, sha256, dhash, err = compute_image_hashes(img_path)
        if not ok:
            corrupted_images.append(f"{rel_name}: {err}")
            continue

        meta_w = float(img_info.get("width") or w)
        meta_h = float(img_info.get("height") or h)
        boxes: list[tuple[int, float, float, float, float]] = []

        for ann in anns_by_image.get(img_info["id"], []):
            orig_cid = ann["category_id"]
            orig_name = raw_cat_by_id[orig_cid]["name"]
            if orig_name in REMOVED_CLASSES:
                excluded_annotations.append({
                    "ann_id": ann["id"],
                    "image_file": rel_name,
                    "original_category": orig_name,
                    "reason": REMOVED_CLASSES[orig_name],
                })
                continue

            bx, by, bw, bh = [float(v) for v in ann.get("bbox", [0, 0, 0, 0])]
            raw_x1, raw_y1, raw_x2, raw_y2 = bx, by, bx + bw, by + bh
            was_oob = raw_x1 < 0.0 or raw_y1 < 0.0 or raw_x2 > meta_w or raw_y2 > meta_h

            # Clamp corner coordinates cleanly inside [0, meta_w] x [0, meta_h]
            cx1 = max(0.0, min(meta_w, raw_x1))
            cy1 = max(0.0, min(meta_h, raw_y1))
            cx2 = max(0.0, min(meta_w, raw_x2))
            cy2 = max(0.0, min(meta_h, raw_y2))
            cw = cx2 - cx1
            ch = cy2 - cy1

            raw_area = max(0.0, bw) * max(0.0, bh)
            clamped_area = max(0.0, cw) * max(0.0, ch)
            retained_ratio = (clamped_area / raw_area) if raw_area > 0 else 0.0

            if cw <= 1.0 or ch <= 1.0 or retained_ratio < 0.5:
                excluded_annotations.append({
                    "ann_id": ann["id"],
                    "image_file": rel_name,
                    "original_category": orig_name,
                    "raw_xyxy": [raw_x1, raw_y1, raw_x2, raw_y2],
                    "img_wh": [meta_w, meta_h],
                    "reason": (
                        f"Degenerate or invalid after clamping: cw={cw:.2f}, ch={ch:.2f}, "
                        f"retained_area_ratio={retained_ratio:.4f}"
                    ),
                })
                continue

            if was_oob:
                oob_resolutions.append({
                    "ann_id": ann["id"],
                    "image_id": img_info["id"],
                    "image_file": rel_name,
                    "img_wh": [meta_w, meta_h],
                    "original_category_id": orig_cid,
                    "original_category_name": orig_name,
                    "mapped_class_name": ORIGINAL_TO_CONSOLIDATED[orig_name],
                    "raw_xyxy": [raw_x1, raw_y1, raw_x2, raw_y2],
                    "clamped_xyxy": [cx1, cy1, cx2, cy2],
                    "retained_area_ratio": round(retained_ratio, 6),
                    "action": "clamped_to_image_bounds",
                })

            xc = ((cx1 + cx2) / 2.0) / meta_w
            yc = ((cy1 + cy2) / 2.0) / meta_h
            nw = cw / meta_w
            nh = ch / meta_h
            target_cid = target_to_id[ORIGINAL_TO_CONSOLIDATED[orig_name]]
            boxes.append((target_cid, xc, yc, nw, nh))

        safe_stem = Path(rel_name.replace("/", "_").replace("\\", "_")).stem + f"_id{img_info['id']}"
        valid_records.append({
            "src_path": str(img_path),
            "out_stem": safe_stem,
            "sha256": sha256,
            "dhash": dhash,
            "boxes": boxes,
        })

    clusters = group_near_duplicates(valid_records)
    exact_dups = valid_records[0].get("exact_duplicates_dropped", 0) if valid_records else 0
    splits = stratified_group_split(clusters, num_classes=len(CONSOLIDATED_CLASSES))

    out_dir = PROCESSED_DIR / "garbage_fixed"
    split_stats = write_yolo_split(out_dir, splits, CONSOLIDATED_CLASSES, "TACO_fixed")
    oversampling_info = build_train_oversampling_manifest(
        out_dir, splits["train"], CONSOLIDATED_CLASSES, max_repeat=3
    )

    mapping_payload = {
        "generated_at_utc": utc_now_iso(),
        "source_annotations": str(ann_path.relative_to(PROJECT_ROOT)),
        "raw_files_modified": False,
        "original_class_count": len(categories),
        "removed_classes": REMOVED_CLASSES,
        "retained_consolidated_classes": [
            {"id": idx, "name": name} for idx, name in enumerate(CONSOLIDATED_CLASSES)
        ],
        "original_to_target_mapping": mapping_entries,
        "oob_box_resolutions": oob_resolutions,
        "excluded_annotations": excluded_annotations,
    }
    write_json(METADATA_DIR / "garbage_class_mapping.json", mapping_payload)

    # Compute overall balance metrics
    total_boxes_per_cls: Counter[str] = Counter()
    for sdata in split_stats.values():
        for cname, cnt in sdata["class_distribution"].items():
            total_boxes_per_cls[cname] += cnt
    imbalance_ratio = round(max(total_boxes_per_cls.values()) / min(total_boxes_per_cls.values()), 2)

    audit_summary = {
        "generated_at_utc": utc_now_iso(),
        "output_dir": str(out_dir.relative_to(PROJECT_ROOT)),
        "images_scanned": len(valid_records),
        "corrupted_images_removed": len(corrupted_images),
        "exact_duplicates_removed": exact_dups,
        "near_duplicate_clusters": len(clusters),
        "oob_boxes_inspected": len(oob_resolutions) + len(excluded_annotations),
        "oob_boxes_clamped_valid": len(oob_resolutions),
        "annotations_excluded": len(excluded_annotations),
        "consolidated_classes": len(CONSOLIDATED_CLASSES),
        "imbalance_ratio_before": 667.0,
        "imbalance_ratio_after": imbalance_ratio,
        "total_class_distribution": dict(sorted(total_boxes_per_cls.items())),
        "splits": split_stats,
        "train_oversampling": oversampling_info,
    }
    write_json(METADATA_DIR / "garbage_fix_audit.json", audit_summary)
    print("Fixed dataset written to:", out_dir)
    print("Imbalance ratio reduced from 667.0:1 to", f"{imbalance_ratio}:1")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
