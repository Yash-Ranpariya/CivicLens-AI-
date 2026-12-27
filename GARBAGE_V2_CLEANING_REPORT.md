# CivicLens AI — `garbage_v2` Cleaning, Tiling & Alignment Report

**Created:** 2026-12-24  
**Builder Script:** [scripts/build_v2_datasets.py](file:///c:/Users/yashr/Downloads/civil/scripts/build_v2_datasets.py) (`--dataset garbage_v2`)  
**Manifest / Transformation Backup Log:** [data/metadata/garbage_v2_manifest.json](file:///c:/Users/yashr/Downloads/civil/data/metadata/garbage_v2_manifest.json)  
**Source Preserved Untouched:** `data/raw/garbage/` and `data/processed/garbage_fixed/` (`0` files modified or deleted)  
**Storage Path:** `D:\civiclens_datasets\garbage_v2` exposed cleanly at `data/processed/garbage_v2` (`data/processed/garbage_v2/data.yaml`)

---

## 1. Transformations Applied (`garbage_fixed` → `garbage_v2`)

1. **Test Split Preserved Byte-for-Byte Identical (`225` images / `758` boxes):**
   - Copied `garbage_fixed/test/` verbatim and verified **`225 / 225` exact `SHA256` matches** on images and `.txt` labels. Zero test boxes or annotations were modified (`batch_11_000008_id209.txt:3` `area=0.9419` documented untouched per test-integrity rule).
2. **EXIF Orientation Normalization (`560` rotated JPEGs baked upright):**
   - Applied `ImageOps.exif_transpose` to all `train` and `val` images (`max_side <= 1600px`, JPEG quality `94`), physically aligning image dimensions with normalized YOLO labels so no loader depends on EXIF tags at runtime.
3. **Intra-Train Near-Duplicate Removal (`-2` frames):**
   - Removed **`2` redundant near-duplicate frames (`dHash <= 2`)** inside `train` while keeping the higher-box / sharper shot:
     - `data/processed/garbage_fixed/train/images/batch_6_000047_id1131.jpg` (`dHash=1` vs `batch_6_000019_id1157.jpg`)
     - `data/processed/garbage_fixed/train/images/batch_7_000000_id1173.jpg` (`dHash=0` vs `batch_8_000005_id1305.jpg`)
   - Left **`1,049` unique clean base `train` images**.
4. **Overlapping `2×2` Small-Object Tiling (`+2,321` train tiles):**
   - For high-resolution `train` images (`max(W, H) >= 1600px`) containing small objects (`area < 0.5%`) or minority/micro classes (`plastic_bottle`, `cap_lid_tab`, `metal_can`, `glass`, `styrofoam_foam`, `cigarette`, `other_litter`), generated `2×2` overlapping tiles (`15%` overlap, capped at `<= 1280px`).
   - Enforced strict bounding-box projection & alignment: retained boxes only where **`visible_intersection_area / original_box_area >= 0.45`** and pixel width/height `>= 4 px`, clamped cleanly to `[0.0, 1.0]`.
5. **Targeted Minority Class Geometric & Photometric Augmentation (`+444` train images):**
   - Replaced `garbage_fixed`'s verbatim `train_oversampled.txt` repeats (`151` duplicate paths) with **true horizontally flipped + mild contrast/brightness jittered** (`alpha in [0.92, 1.12]`, `beta in [-10, +10]`, exact `xc -> 1.0 - xc`) samples for images containing `glass`, `styrofoam_foam`, `metal_can`, and `plastic_bottle` (`train` only).

---

## 2. Class Distribution & Resolution Summary (`garbage_v2`)

| Class ID | Class Name | `train` Base Images (`v1`) | `train` Imgs (`v2`) | `train` Boxes (`v2`) | `val` Imgs / Boxes | `test` Imgs / Boxes *(Untouched)* |
|---:|---|---:|---:|---:|---:|---:|
| `0` | `plastic_bag_wrapper` | `359` | `935` | `1,443` | `75` / `139` | `88` / `142` |
| `1` | `plastic_bottle` | `190` | `784` | `915` | `38` / `51` | `35` / `51` |
| `2` | `plastic_container_utensil` | `294` | `834` | `1,190` | `47` / `98` | `61` / `98` |
| `3` | `cap_lid_tab` | `250` | `932` | `1,157` | `52` / `72` | `54` / `73` |
| `4` | `metal_can` | `172` | `740` | `990` | `29` / `55` | `32` / `56` |
| `5` | `paper_cardboard` | `250` | `710` | `918` | `50` / `75` | `47` / `76` |
| `6` | `glass` | `83` | `347` | **`613`** *(vs `165`)* | `11` / `36` | `1` / `53` |
| `7` | `styrofoam_foam` | `70` | `294` | **`377`** *(vs `98`)* | `17` / `21` | `15` / `21` |
| `8` | `cigarette` | `172` | `605` | **`1,346`** *(vs `463`)* | `28` / `102` | `27` / `102` |
| `9` | `other_litter` | `228` | `776` | `1,208` | `48` / `85` | `28` / `86` |
| **Total** | **`10` classes** | `1,051` | **`3,814`** | **`10,157`** *(vs `3,292`)* | `224` / `734` | `225` / `758` |

- **Small-Object Shift Inside `train`:** `< 0.25%` area box share dropped from `43.56%` → **`37.65%`**, and resolved boxes `>= 16×16 px` at `640px` grew **`3.37×`** (`2,104` → **`7,097` boxes**).
- **Imbalance Ratio (`max / min` boxes in `train`):** Reduced from **`5.81×` → `3.83×`**.
- **Visual Verification:** Side-by-side Before/After aligned tiles & flipped minority images inspected at [reports/v2_comparison/garbage_v2_before_after.jpg](file:///c:/Users/yashr/Downloads/civil/reports/v2_comparison/garbage_v2_before_after.jpg) (`0` box drift observed).
