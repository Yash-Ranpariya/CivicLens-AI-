"""Standalone independent validator for CivicLens AI v2 datasets (garbage_v2 & pothole_v2)."""

from __future__ import annotations

import concurrent.futures
import hashlib
import json
import os
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import cv2
import numpy as np
import yaml
from PIL import Image

ROOT = Path(r"c:\Users\yashr\Downloads\civil")
os.environ.setdefault("YOLO_CONFIG_DIR", str(ROOT / ".ultralytics"))
from ultralytics.data.utils import check_det_dataset  # noqa: E402

OUT_JSON = Path(r"C:\Users\yashr\.gemini\antigravity\brain\768f9bb6-79f5-421e-9317-7869b78b9c12\scratch\v2_validation_results.json")
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def sha256_bytes(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def dhash64_bytes(raw: bytes) -> tuple[bool, int]:
    arr = np.frombuffer(raw, dtype=np.uint8)
    gray = cv2.imdecode(arr, cv2.IMREAD_GRAYSCALE)
    if gray is None:
        return False, 0
    h, w = gray.shape
    sc = min(1.0, 640.0 / max(w, h, 1))
    g640 = cv2.resize(gray, (max(1, int(w * sc)), max(1, int(h * sc))), interpolation=cv2.INTER_AREA) if sc < 1.0 else gray
    resized = cv2.resize(g640, (9, 8), interpolation=cv2.INTER_AREA)
    diff = resized[:, 1:] > resized[:, :-1]
    v = 0
    for b in diff.flatten():
        v = (v << 1) | int(bool(b))
    return True, v


def iou(a, b) -> float:
    x1, y1 = max(a[1] - a[3] / 2, b[1] - b[3] / 2), max(a[2] - a[4] / 2, b[2] - b[4] / 2)
    x2, y2 = min(a[1] + a[3] / 2, b[1] + b[3] / 2), min(a[2] + a[4] / 2, b[2] + b[4] / 2)
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    u = a[3] * a[4] + b[3] * b[4] - inter
    return inter / u if u > 0 else 0.0


def inspect_entry(task: tuple[Path, Path, str, int, bool]) -> dict:
    p, lp, split, nc, check_pil_verify = task
    raw = p.read_bytes()
    sh = hashlib.sha256(raw).hexdigest()
    corrupt = False
    if check_pil_verify or split in ("val", "test"):
        try:
            with Image.open(p) as im:
                im.verify()
        except Exception:
            corrupt = True
    ok_cv, dh = dhash64_bytes(raw)
    if not ok_cv:
        corrupt = True

    missing_lbl = not lp.exists()
    empty_lbl = False
    invalid_cls = 0
    oob = 0
    zero_area = 0
    same_dup = 0
    malformed = []
    parsed = []

    if not missing_lbl:
        lines = [ln.strip() for ln in lp.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        if not lines:
            empty_lbl = True
        for ln in lines:
            ps = ln.split()
            if len(ps) != 5:
                malformed.append(f"malformed line in {lp}: {ln}")
                continue
            cid = int(ps[0])
            xc, yc, bw, bh = map(float, ps[1:])
            if cid < 0 or cid >= nc:
                invalid_cls += 1
                continue
            if bw <= 0 or bh <= 0:
                zero_area += 1
                continue
            if xc - bw / 2 < -1e-4 or yc - bh / 2 < -1e-4 or xc + bw / 2 > 1.0001 or yc + bh / 2 > 1.0001:
                oob += 1
            parsed.append((cid, xc, yc, bw, bh))
        for a, b in combinations(parsed, 2):
            if a[0] == b[0] and iou(a, b) >= 0.85 and split != "test":
                same_dup += 1

    return {
        "p": str(p),
        "sh": sh,
        "dh": dh,
        "corrupt": corrupt,
        "missing_lbl": missing_lbl,
        "empty_lbl": empty_lbl,
        "invalid_cls": invalid_cls,
        "oob": oob,
        "zero_area": zero_area,
        "same_dup": same_dup,
        "malformed": malformed,
        "parsed": parsed,
    }


def validate_one(name: str, ds_dir: Path, orig_test_dir: Path, check_exif_verify: bool = False) -> dict:
    yaml_path = ds_dir / "data.yaml"
    cfg = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    nc = int(cfg["nc"])
    names = {int(k): str(v) for k, v in cfg["names"].items()}

    ultra_info = check_det_dataset(str(yaml_path))

    split_stats = {}
    shas_by_split = defaultdict(set)
    train_dhs = []
    val_test_dhs = {"val": [], "test": []}
    cross_sha_leaks = Counter()
    cross_dhash_leaks = Counter()
    errors = []

    for split in ("train", "val", "test"):
        img_dir = ds_dir / split / "images"
        lbl_dir = ds_dir / split / "labels"
        imgs = sorted([p for p in img_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS])
        lbls = sorted([p for p in lbl_dir.iterdir() if p.is_file() and p.suffix.lower() == ".txt"])
        img_stems = {p.stem for p in imgs}
        orphans = [p.name for p in lbls if p.stem not in img_stems]
        if orphans:
            errors.append(f"{split}: {len(orphans)} orphan labels")

        tasks = [(p, lbl_dir / f"{p.stem}.txt", split, nc, check_exif_verify) for p in imgs]
        missing_lbl = empty_lbl = corrupt = invalid_cls = oob = zero_area = same_dup = total_boxes = 0
        cls_boxes = Counter()
        cls_imgs = Counter()

        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            for r in ex.map(inspect_entry, tasks, chunksize=32):
                if r["corrupt"]:
                    corrupt += 1
                    errors.append(f"corrupt image: {r['p']}")
                shas_by_split[split].add(r["sh"])
                if split == "train":
                    train_dhs.append(r["dh"])
                else:
                    val_test_dhs[split].append(r["dh"])
                if r["missing_lbl"]:
                    missing_lbl += 1
                    errors.append(f"missing label for: {r['p']}")
                if r["empty_lbl"]:
                    empty_lbl += 1
                invalid_cls += r["invalid_cls"]
                oob += r["oob"]
                zero_area += r["zero_area"]
                same_dup += r["same_dup"]
                errors.extend(r["malformed"])
                seen = set()
                for cid, *_ in r["parsed"]:
                    cls_boxes[cid] += 1
                    seen.add(cid)
                    total_boxes += 1
                for cid in seen:
                    cls_imgs[cid] += 1

        split_stats[split] = {
            "images": len(imgs),
            "empty_labels": empty_lbl,
            "missing_labels": missing_lbl,
            "orphan_labels": len(orphans),
            "corrupt": corrupt,
            "invalid_cls": invalid_cls,
            "oob": oob,
            "zero_area": zero_area,
            "same_cls_dup_non_test": same_dup,
            "total_boxes": total_boxes,
            "classes_present": sum(1 for k in names if cls_boxes[k] > 0),
            "class_boxes": {names[k]: cls_boxes[k] for k in sorted(names)},
            "class_images": {names[k]: cls_imgs[k] for k in sorted(names)},
        }

    for a, b in (("train", "val"), ("train", "test"), ("val", "test")):
        overlap = shas_by_split[a] & shas_by_split[b]
        if overlap:
            cross_sha_leaks[f"{a}-{b}"] = len(overlap)

    t_arr = np.array(train_dhs, dtype=np.uint64)
    lut = np.array([bin(i).count("1") for i in range(256)], dtype=np.uint8)
    for sp in ("val", "test"):
        cnt = 0
        for vdh in val_test_dhs[sp]:
            xor = t_arr ^ np.uint64(vdh)
            if int(lut[xor.view(np.uint8).reshape(-1, 8)].sum(axis=1).min()) <= 4:
                cnt += 1
        if cnt:
            cross_dhash_leaks[f"train-{sp}"] = cnt

    orig_imgs = sorted([p for p in (orig_test_dir / "images").iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS])
    test_sha_matches = 0
    for op in orig_imgs:
        np_img = ds_dir / "test" / "images" / op.name
        olb = orig_test_dir / "labels" / f"{op.stem}.txt"
        nlb = ds_dir / "test" / "labels" / f"{op.stem}.txt"
        if np_img.exists() and nlb.exists() and sha256_bytes(op) == sha256_bytes(np_img) and sha256_bytes(olb) == sha256_bytes(nlb):
            test_sha_matches += 1

    return {
        "dataset": name,
        "yaml_ok": bool(ultra_info),
        "splits": split_stats,
        "cross_split_sha_leaks": dict(cross_sha_leaks),
        "cross_split_dhash_leaks_vs_train": dict(cross_dhash_leaks),
        "orig_test_exact_sha256_matched": f"{test_sha_matches}/{len(orig_imgs)}",
        "errors": errors,
        "READY_FOR_TRAINING_APPROVAL": len(errors) == 0 and len(cross_sha_leaks) == 0 and sum(cross_dhash_leaks.values()) == 0 and test_sha_matches == len(orig_imgs),
    }


def main() -> None:
    res = {
        "garbage_v2": validate_one(
            "garbage_v2",
            ROOT / "data" / "processed" / "garbage_v2",
            ROOT / "data" / "processed" / "garbage_fixed" / "test",
            check_exif_verify=True,
        ),
        "pothole_v2": validate_one(
            "pothole_v2",
            ROOT / "data" / "processed" / "pothole_v2",
            ROOT / "data" / "processed" / "road_damage" / "test",
            check_exif_verify=False,
        ),
    }
    OUT_JSON.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
