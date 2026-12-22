# CivicLens AI — Phase 3A: Garbage Dataset Fix & Re-Audit Report

**Report Date:** `2026-12-22`  
**Source Raw Dataset (Unmodified):** `data/raw/garbage/extracted/TACO/data/annotations.json`  
**Fixed Dataset Output:** `data/processed/garbage_fixed/`  
**Class Mapping & Fix Log:** `data/metadata/garbage_class_mapping.json`  
**Training Status:** Not started (awaiting review of fixed dataset & validation pass)

---

## 1. Summary of Fixes Applied

| Audit Issue (Phase 2) | Before (`data/processed/garbage/`) | After (`data/processed/garbage_fixed/`) |
|---|---|---|
| Out-of-bounds YOLO boxes | `7` boxes in `train` overflowing `[0, 1]` | **`0`** (`7/7` logically valid boxes clamped to `[0, W] × [0, H]`; `0` excluded) |
| Zero-instance class | `Plastified paper bag` (`id=35`, `0` boxes) | **Documented & removed** (`id=35` preserved in `garbage_class_mapping.json`) |
| Class taxonomy | `60` classes (`59` non-zero) | **`10` consolidated waste classes** (all `0..59` original IDs preserved in mapping) |
| Class imbalance ratio (`max / min`) | **`667.0 : 1`** (`667` vs `1`) | **`6.07 : 1`** raw (`850` vs `140`), **`3.35 : 1`** in train oversampling manifest |
| Missing classes in `val` / `test` | `12` missing in `val`, `9` missing in `test` | **`0` missing** (`10/10` classes well-represented in `train`, `val`, and `test`) |
| Cross-split leakage | `0` exact / near-duplicate overlap | **`0` exact SHA-256, `0` stem, `0` perceptual dHash (`<= 4`) overlap** |
| Validation verdict | **NOT READY** | **READY** (`status='valid'`, `passed=True`, `error_count=0`) |

---

## 2. Out-of-Bound Bounding Box Audit (`7` Boxes)

All `4,784` raw annotations in `annotations.json` were inspected. Exactly `7` annotations had negative edge coordinates (`-0.5 px` to `-1.32 px`) caused by annotation padding at the top/left border. Because clamping `[x1, y1, x2, y2]` to `[0, W] × [0, H]` preserved `>= 99.49%` of every box's area with positive pixel dimensions (`>= 197 × 307 px`), all `7` corrections were logically valid and **0 annotations required exclusion**:

| Ann ID | Image File (`W × H`) | Original Class → Mapped Class | Raw `[x1, y1, x2, y2]` | Clamped `[x1, y1, x2, y2]` | Retained Area | Action |
|---:|---|---|---|---|---:|---|
| `371` | `batch_10/000008.jpg` (`1824×4000`) | `Plastic film` → `plastic_bag_wrapper` | `[1003.0, -1.0, 1790.0, 410.0]` | `[1003.0, 0.0, 1790.0, 410.0]` | `99.76%` | Clamped |
| `387` | `batch_10/000011.jpg` (`4000×1824`) | `Plastic film` → `plastic_bag_wrapper` | `[1408.0, -1.0, 1777.0, 470.0]` | `[1408.0, 0.0, 1777.0, 470.0]` | `99.79%` | Clamped |
| `707` | `batch_11/000008.jpg` (`1824×4000`) | `Styrofoam piece` → `styrofoam_foam` | `[0.0, -1.0, 1352.0, 2363.0]` | `[0.0, 0.0, 1352.0, 2363.0]` | `99.96%` | Clamped |
| `859` | `batch_11/000077.jpg` (`3024×4032`) | `Unlabeled litter` → `other_litter` | `[-1.0, 366.0, 197.0, 673.0]` | `[0.0, 366.0, 197.0, 673.0]` | `99.49%` | Clamped |
| `1621` | `batch_13/000056.jpg` (`3120×4160`) | `Normal paper` → `paper_cardboard` | `[799.0, -1.0, 1291.0, 483.0]` | `[799.0, 0.0, 1291.0, 483.0]` | `99.79%` | Clamped |
| `1777` | `batch_14/000048.jpg` (`842×474`) | `Clear plastic bottle` → `plastic_bottle` | `[171.03, -1.32, 689.39, 412.12]` | `[171.03, 0.0, 689.39, 412.12]` | `99.68%` | Clamped |
| `2186` | `batch_15/000078.jpg` (`2448×3264`) | `Paper bag` → `paper_cardboard` | `[1311.0, -0.5, 1597.0, 588.5]` | `[1311.0, 0.0, 1597.0, 588.5]` | `99.92%` | Clamped |

---

## 3. Zero-Instance Class Investigation & Class Remapping

- **Investigation of `"Plastified paper bag"` (Original ID `35`, Supercategory `Paper bag`):**
  - Defined in the `categories` array of `annotations.json`, but **`0` out of `4,784` annotations** in the official Zenodo `3587843` release reference `category_id = 35`.
  - Documented as `status: "removed"` in `data/metadata/garbage_class_mapping.json` and excluded from active training classes.
- **Consolidated `10`-Class Mapping (All Original IDs `0..59` Preserved in `garbage_class_mapping.json`):**

| Target ID | Target Class | Consolidated Original TACO Classes (with Original IDs) | Total Boxes |
|---:|---|---|---:|
| `0` | `plastic_bag_wrapper` | `Plastic film` (36), `Six pack rings` (37), `Garbage bag` (38), `Other plastic wrapper` (39), `Single-use carrier bag` (40), `Polypropylene bag` (41), `Crisp packet` (42) | `850` |
| `1` | `plastic_bottle` | `Other plastic bottle` (4), `Clear plastic bottle` (5) | `335` |
| `2` | `plastic_container_utensil` | `Carded blister pack` (3), `Disposable plastic cup` (21), `Other plastic cup` (24), `Other plastic` (29), `Spread tub` (43), `Tupperware` (44), `Disposable food container` (45), `Other plastic container` (47), `Plastic glooves` (48), `Plastic utensils` (49), `Squeezable tube` (54), `Plastic straw` (55) | `642` |
| `3` | `cap_lid_tab` | `Plastic bottle cap` (7), `Metal bottle cap` (8), `Plastic lid` (27), `Metal lid` (28), `Pop tab` (50) | `475` |
| `4` | `metal_can` | `Battery` (1), `Aluminium blister pack` (2), `Aluminium foil` (0), `Food Can` (10), `Aerosol` (11), `Drink can` (12), `Scrap metal` (52) | `363` |
| `5` | `paper_cardboard` | `Toilet tube` (13), `Other carton` (14), `Egg carton` (15), `Drink carton` (16), `Corrugated carton` (17), `Meal carton` (18), `Pizza box` (19), `Paper cup` (20), `Magazine paper` (30), `Tissues` (31), `Wrapping paper` (32), `Normal paper` (33), `Paper bag` (34), `Paper straw` (56) | `497` |
| `6` | `glass` | `Glass bottle` (6), `Broken glass` (9), `Glass cup` (23), `Glass jar` (26) | `254` |
| `7` | `styrofoam_foam` | `Foam cup` (22), `Foam food container` (46), `Styrofoam piece` (57) | `140` |
| `8` | `cigarette` | `Cigarette` (59) | `667` |
| `9` | `other_litter` | `Food waste` (25), `Rope & strings` (51), `Shoe` (53), `Unlabeled litter` (58) | `561` |

---

## 4. Split Distribution, Class Balance & Imbalance Handling

Using rarity-first stratified clustering over the `1,494` perceptual dHash clusters (`1,500` images total, `0` corrupted, `0` exact duplicates):

| Class | Train Boxes (`1,051` imgs) | Val Boxes (`224` imgs) | Test Boxes (`225` imgs) | Train Oversampled (`1,202` entries) |
|---|---:|---:|---:|---:|
| `plastic_bag_wrapper` | `569` | `139` | `142` | `656` |
| `cigarette` | `463` | `102` | `102` | `518` |
| `plastic_container_utensil` | `446` | `98` | `98` | `492` |
| `other_litter` | `390` | `85` | `86` | `470` |
| `paper_cardboard` | `346` | `75` | `76` | `393` |
| `cap_lid_tab` | `330` | `72` | `73` | `381` |
| `metal_can` | `252` | `55` | `56` | `273` |
| `plastic_bottle` | `233` | `51` | `51` | `262` |
| `glass` | `165` | `36` | `53` | `330` |
| `styrofoam_foam` | `98` | `21` | `21` | `196` |
| **Total Boxes** | **`3,292`** | **`734`** | **`758`** | **`3,971`** |

- **Imbalance Mitigation Without Fabricating Data:**
  1. **Repeat-Factor Sampling (Train-Only):** `data/processed/garbage_fixed/train_oversampled.txt` (`1,202` entries from the `1,051` unique training images: `900` images sampled `1×`, `151` rare-class images sampled `2×`), lifting `styrofoam_foam` (`98 → 196`) and `glass` (`165 → 330`) to reduce training imbalance to **`3.35 : 1`**. Zero `val`/`test` images appear in `train_oversampled.txt`.
  2. **On-the-Fly Training Augmentation:** `configs/train_garbage.yaml` configures `mosaic=1.0`, `mixup=0.15`, `degrees=10.0`, `scale=0.5`, `fliplr=0.5`, `hsv_h=0.015`, `hsv_s=0.7`, `hsv_v=0.4` against `data/processed/garbage_fixed/data_oversampled.yaml`.

---

## 5. Independent Validation & Leakage Audit Results

- **YOLO Format & Label Integrity (`validate_yolo_dataset`):** `status = "valid"`, `passed = True`, `error_count = 0`, `nc = 10`.
- **Corner/Edge Bounding Box Check:** **`0`** out-of-bounds boxes (`xc ± w/2` and `yc ± h/2` strictly inside `[0, 1]`).
- **Cross-Split Data Leakage Check:**
  - Exact SHA-256 hash overlap across `train` / `val` / `test`: **`0`**
  - Filename stem overlap across `train` / `val` / `test`: **`0`**
  - Perceptual dHash near-duplicate overlap (`Hamming <= 4`): **`0`**
  - `train_oversampled.txt` non-train entries: **`0`** (`0` missing paths).
- **Original Raw Data:** `data/raw/garbage/` untouched (`TACO.zip` and `extracted/TACO/` unmodified).

**Final Garbage Dataset Status (`data/processed/garbage_fixed/`):** **READY FOR TRAINING**
