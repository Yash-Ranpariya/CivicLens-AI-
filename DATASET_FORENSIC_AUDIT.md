# CivicLens AI — Complete Dataset Forensic Audit (`CURRENT FINAL` Datasets)

**Audit Scope (Strictly Read-Only):** Audited all **`35,158` images** and **`54,851` YOLO annotations** across the active configurations on disk without altering, deleting, or relabeling any image/label or retraining any model:
1. **Garbage Detection (`TACO Fixed`):** `data/processed/garbage_fixed/` (`data.yaml` + `data_oversampled.yaml`, `configs/train_garbage.yaml`)
2. **Pothole / Road Damage (`RDD2022`):** `data/processed/road_damage/` (`data.yaml`, `configs/train_pothole.yaml`)
3. **Water Leakage (`Roboflow v1`):** `data/processed/water_leakage/` (`data.yaml`, `configs/train_water_leakage.yaml`)

**Companion Audit Reports (Phase 7 Suite):**
- Class distribution & scale report: [CLASS_IMBALANCE_REPORT.csv](file:///c:/Users/yashr/Downloads/civil/CLASS_IMBALANCE_REPORT.csv)
- Invalid & flagged box report: [INVALID_ANNOTATIONS_REPORT.csv](file:///c:/Users/yashr/Downloads/civil/INVALID_ANNOTATIONS_REPORT.csv) (`58` flagged boxes)
- Image & visual quality report: [IMAGE_QUALITY_REPORT.md](file:///c:/Users/yashr/Downloads/civil/IMAGE_QUALITY_REPORT.md)
- Pairwise leakage report: [DATASET_LEAKAGE_REPORT.md](file:///c:/Users/yashr/Downloads/civil/DATASET_LEAKAGE_REPORT.md)
- Model accuracy root-cause diagnosis: [MODEL_ACCURACY_DIAGNOSIS.md](file:///c:/Users/yashr/Downloads/civil/MODEL_ACCURACY_DIAGNOSIS.md)
- Actionable improvement roadmap: [DATASET_IMPROVEMENT_PLAN.md](file:///c:/Users/yashr/Downloads/civil/DATASET_IMPROVEMENT_PLAN.md)
- Visual annotated class grids (`19` files): `reports/forensic_samples/`

---

## 1. Phase 1 Inventory & Structural Integrity Summary

| Metric | `garbage_fixed` (`YOLO11n`: `0.1914`) | `road_damage` (`YOLO11n`: `0.5091`) | `water_leakage` (`YOLO11s`: `0.8885`) |
|---|---|---|---|
| **Active YAML / Classes (`nc`)** | `data_oversampled.yaml` (`10` classes `0..9`) | `data.yaml` (`4` classes `D00, D10, D20, D40`) | `data.yaml` (`1` class `'0'`) |
| **Total Unique Images** | **`1,500`** | **`30,223`** | **`3,435`** |
| **Split Counts (`train / val / test`)** | `1,051` *(1,202 oversampled)* / `224` / `225` | `21,634` / `4,356` / `4,233` | `2,487` / `491` / `457` |
| **Total Bounding Boxes (`train / val / test`)** | `3,292` / `734` / `758` (**`4,784`**) | `31,171` / `6,403` / `6,199` (**`43,773`**) | `4,485` / `925` / `884` (**`6,294`**) |
| **Missing Labels / Images Without Labels** | `0` / `0` | `0` / `0` | `0` / `0` |
| **Orphan Labels (`.txt` Without Image)** | `0` | `0` | `0` |
| **Empty (`0`-Line) Label Files** | `0` (`0.0%`) | **`9,371` (`31.01%`)** (`6,750` train / `1,325` val / `1,296` test) | `0` (`0.0%`) |
| **Invalid Class IDs / Malformed Lines** | `0` / `0` | `0` / `0` | `0` / `0` |
| **Out-of-Bounds / Zero-Area Boxes** | `0` / `0` | `0` / `0` | `0` / `0` |
| **Corrupt Images (`PIL.verify`)** | `0` | `0` | `0` |
| **Flagged Extreme Boxes (`INVALID_ANNOTATIONS_REPORT.csv`)** | `2` (`aspect=26.2`, `area=0.9419`) | **`38`** (`31` `aspect>20` up to `48.2`, `3` `area>0.90`, `4` same-class `IoU>=0.85`) | **`18`** (`area=0.908–0.942` whole-image boxes) |
| **Tiny Boxes (`< 16×16 px` at `640px` infer)** | **`1,833 / 4,784` (`38.3%`)** (`45.65%` in test!) | `995 / 43,773` (`2.27%`) (`D40 <0.25%` area = `21.39%`) | `48 / 6,294` (`0.76%`) |

---

## 2. Phase 2 Class Distribution & Imbalance Findings

Full per-split numbers reside in [CLASS_IMBALANCE_REPORT.csv](file:///c:/Users/yashr/Downloads/civil/CLASS_IMBALANCE_REPORT.csv).

- **`garbage_fixed` (`5.81×` base train imbalance; `3.35×` in `train_oversampled.txt`; `6.76×` in `test`):**
  - *Underrepresented (<100 train imgs):* `styrofoam_foam` (`70` imgs / `98` boxes, `2.98%` share), `glass` (`83` imgs / `165` boxes, `5.01%`), `metal_can` (`172` imgs / `252` boxes), `plastic_bottle` (`190` imgs / `233` boxes).
  - *Severe Test Stratification Defect:* `test` contains all `10` classes, **but `glass` (`53` test boxes) appears in only `1` single test image** (`images_with_class = 1`), `94.34% < 0.25%` area.
- **`road_damage` (`2.81×` train imbalance; `3.11×` test imbalance):**
  - *Country × Class Skew:* `India` (`7,706` imgs) holds `3,187` (`52.4%`) of all `D40` potholes yet has **`58.18%` empty labels** (`4,483`) and only `68` `D10` cracks. `United_States` (`4,804` imgs) has `0%` empty labels and `6,747` `D00` cracks yet only `135` `D40` potholes. `Czech` (`2,829` imgs) is **`62.11%` empty**.
  - *Pothole Scarcity:* `D40` appears in only `2,504 / 21,634` (`11.57%`) train images (`14.17%` of boxes; median `0.60%` area).
- **`water_leakage` (`1.00×` single class `'0'`):** All `3,435` images contain class `0` (`train`: `4,485`, `val`: `925`, `test`: `884` boxes).

---

## 3. Phases 3–5 Key Findings Summary

1. **Garbage (`0.1914` mAP@50) — Confirmed Data Bottleneck:** `43.6%` of train boxes (`50.92%` test) shrink under `0.25%` area when `2815×3264` photos are resized to `640px`, erasing `96.08%` of `cigarette`, `92.45%` of `glass`, `79.07%` of `other_litter`, and `58.90%` of `cap_lid_tab` below `16×16 px`. Combined with `1,051` base images and `1`-image test `glass`, model predictions miss `37%–67%` of tiny classes as `background`.
2. **Pothole / Road Damage (`0.5091` mAP@50, `D40 = 0.3503`) — Confirmed Multi-Factor Bottleneck:** `31.01%` empty backgrounds (`58.2%` India / `62.1%` Czech), `3.11×` minority & small `D40` boxes (`21.39% < 0.25%`), `18%` `D40 -> D20` overlap/confusion (`40` ground-truth overlaps), `222` blurry dashcams, `13,284` border-clipped boxes, `172` cross-split sequential near-dups, and under-converged 12-epoch local `YOLO11n` budget explain the `0.3503` `D40` ceiling.
3. **Water Leakage (`0.8885` mAP@50) — Inflated by Split Leakage & Synthetic Media:** Zero class imbalance and large boxes (`12–14%` median), **but** `237` shared `.mp4`/web source groups (`100` `train–val`, `98` `train–test`, `83` `val–test`) plus `34` cross-split `dHash <= 4` pairs and `90` watermarked stock photos inflate test scores compared to unseen Pune field drainage/pipe bursts.

---

## 4. Check Limitations (Audit Honesty Disclosure)
- **Exact Duplicate Labels in Roboflow Rotations (`water_leakage`):** Standard 64-bit `dHash` detects identical/near-identical orientation frames (`34` cross-split pairs), whereas 90°/270° rotated variants alter `dHash` bits and are caught via **source-stem prefix clustering (`237` shared groups across splits)** rather than pixel hashing alone.
- **Unlabeled Road Defects Inside `9,371` Empty RDD2022 Files:** Visual inspection confirmed heavy windshield glare & obscurity in India empty samples (`India_India_000036.jpg`, `000074.jpg`); auditing all `9,371` negative frames individually requires manual/assisted human re-labeling outside an automated read-only audit.
