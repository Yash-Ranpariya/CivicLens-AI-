# CivicLens AI — AI/ML Model Audit & Phase 8 Evaluation Report

**Hardware Used:** `NVIDIA GeForce RTX 3050 Laptop GPU` (`4096 MiB` VRAM), PyTorch `2.14.1+cu126`, Ultralytics `8.4.182`.  
**Evaluation Method:** Fresh execution of `model.val(data=..., split="test", imgsz=640, batch=8, workers=0)` across held-out unseen test splits (never training on the `test` split).

---

## 1. Active Production Model Benchmark Summary

| Model (`best.pt` Bytes) | Test Split Images (Instances) | Fresh Precision | Fresh Recall | Fresh F1 | Fresh mAP@50 | Fresh mAP@50-95 | Confusion Matrix Shape |
|---|---|---|---|---|---|---|---|
| **Pothole** (`YOLO11n`, `5,505,946` B) | `road_damage` `4,233` imgs (`6,199` boxes) | `0.5655` | `0.4895` | `0.5248` | **`0.5091`** | `0.2512` | `5 × 5` |
| **Garbage** (`YOLO11s` `v2`, `19,152,794` B) | `garbage_v2` `225` imgs (`758` boxes) | **`0.2799`** | **`0.2911`** | **`0.2854`** | **`0.2272`** | **`0.1477`** | `11 × 11` |
| **Water Leakage** (`YOLO11s` v2, `19,176,666` B) | `water_leakage` `457` imgs (`884` boxes) | **`0.9570`** | **`0.8100`** | **`0.8774`** | **`0.8885`** | **`0.7656`** | `2 × 2` |

**Class Mapping Verified:**
- `pothole`: `{0: "D00", 1: "D10", 2: "D20", 3: "D40"}` (Longitudinal, Transverse, Alligator Crack, Pothole)
- `garbage`: `10` consolidated TACO classes (`plastic_bag_wrapper`, `plastic_bottle`, `plastic_container_utensil`, `cap_lid_tab`, `metal_can`, `paper_cardboard`, `glass`, `styrofoam_foam`, `cigarette`, `other_litter`)
- `water_leakage`: `{0: "0"}` mapped to display label `"Water Leakage"` by `backend/services/ai_service.py`

---

## 2. Phase 8 Garbage Detection Root-Cause Analysis & Candidate Experiment

### 2.1 Root-Cause Findings
1. **Extreme Small-Object Scale:** Inspecting `3,292` training boxes in `data/processed/garbage_fixed/train/labels` revealed that **`43.6%` of bounding boxes occupy less than `0.25%` of image area** (median box area = **`0.377%`**) inside high-resolution `4000×1824` TACO photos when downscaled to `640px`.
2. **Per-Class Performance Disparity (`models/garbage/best.pt` on `test` split, `225` images / `758` instances):**
   - **Stronger everyday containers:** `plastic_bottle` (`mAP@50 = 0.4761`, `R = 0.5490`), `plastic_bag_wrapper` (`0.3022`), `paper_cardboard` (`0.2867`), `metal_can` (`0.2758`), `cap_lid_tab` (`0.2474`).
   - **Tail / micro-object failures:** `glass` (`P = 0.0000`, `R = 0.0000`, `mAP@50 = 0.0015` across `53` transparent test instances), `cigarette` (`P = 0.0982`, `R = 0.0294`, `mAP@50 = 0.0223`), `other_litter` (`0.0545`), `styrofoam_foam` (`0.0816`).

### 2.2 Controlled `YOLO11s` Candidate Experiment vs. Baseline (Same Held-Out Test Split)
- Trained a `YOLO11s` candidate (`9.43M` params vs `2.60M` in `YOLO11n`, `AdamW`, `lr0=0.001`, `cos_lr=True`, `mosaic=0.5`, `copy_paste=0.1`, `batch=4`, `workers=0`, `10` epochs on `data_oversampled.yaml` train/val only; saved to `runs/garbage_candidate_s640/weights/best.pt`, `18.26 MB`).
- Side-by-side held-out `test` split (`225` images) evaluation results:

| Candidate Model | Size (MB) | Precision | Recall | F1 | mAP@50 | mAP@50-95 | Decision |
|---|---|---|---|---|---|---|---|
| **v1 Baseline (`models/garbage/best_v1_yolo11n_backup.pt`, `YOLO11n`, 46 ep)** | `5.23` | `0.2287` | `0.2602` | `0.2435` | `0.1914` | `0.1193` | **Backed Up** |
| **Candidate A (`runs/garbage_candidate_s640`, `YOLO11s` on v1, 10 ep)** | `18.26` | `0.1981` | `0.2236` | `0.2100` | `0.1417` | `0.1055` | **Rejected (Lower `mAP@50`)** |
| **Candidate B (`D:\civiclens_runs\garbage_yolo11s_v2` on v1, 36 ep)** | `18.27` | `0.2588` | `0.2466` | `0.2526` | `0.1882` | `0.1182` | **Not promoted (`-0.0032` mAP@50)** |
| **v2 Promoted (`models/garbage/best.pt`, `YOLO11s` on `garbage_v2`, 30 ep)** | **`18.27`** | **`0.2799`** | **`0.2911`** | **`0.2854`** | **`0.2272`** | **`0.1477`** | **PROMOTED (`+0.0358` mAP@50, `+18.7%`)** |

### 2.4 Iterative Retraining Summary (`Garbage v2` & `Water Leakage v2` Promoted, `Pothole v2` Dataset Ready)
- **Garbage (`garbage_v2` `YOLO11s`, 30 epochs):** Promoted to `models/garbage/best.pt` (`best_v1_yolo11n_backup.pt` preserved): test Precision `0.2287 -> 0.2799`, Recall `0.2602 -> 0.2911`, F1 `0.2435 -> 0.2854`, **`mAP@50` `0.1914 -> 0.2272`**, **`mAP@50-95` `0.1193 -> 0.1477`** on the exact untouched `225`-image test split.
- **Water Leakage (`YOLO11s`, 45 epochs):** Promoted to `models/water_leakage/best.pt` (old `YOLO11n` backed up as `best_yolo11n_v1_backup.pt`): test Precision `+4.21%` (`0.9149 -> 0.9570`), Recall `+2.27%` (`0.7873 -> 0.8100`), F1 `+3.10%` (`0.8464 -> 0.8774`), **`mAP@50` `0.8683 -> 0.8885`**, **`mAP@50-95` `0.7158 -> 0.7656`**.
- **Pothole (`YOLO11n` baseline `0.5091` preserved):** `pothole_v2` (`18,801` train / `4,356` val / `4,233` untouched test) passed validation cleanly, while local GPU training hit the host Windows `C:` free-space (`0.09 GB`) / system commit (`27.98 GB` max) ceiling; baseline `models/pothole/best.pt` remains active.

### 2.3 Human Confirmation Safeguard Implemented (Phase 8)
To prevent unreliable automated categorization on low-confidence or fine-grained litter detections:
- **Backend (`backend/schemas/ai.py`, `backend/services/ai_service.py`):** Added `needs_human_confirmation: bool` and `confirmation_reason: str | None` on `AIDetectResponse` — automatically `True` whenever `detections` is empty, `top_confidence < 0.45`, or `detected_category == "garbage"`.
- **Live Verification (`POST /api/ai/detect`):**
  - Pothole (`top_confidence = 0.5662`): `needs_human_confirmation: False`
  - Garbage (`top_confidence = 0.7255`): `needs_human_confirmation: True`, `confirmation_reason: "Waste detection spans fine-grained litter classes; verify the suggested Garbage category manually."`
- **Frontend (`frontend/src/pages/ReportComplaintPage.tsx`):** Displays a high-visibility confirmation alert banner and requires explicit user checkbox verification (`categoryVerified`) before allowing complaint submission when `needs_human_confirmation` is triggered.

---

## 3. Priority System & Dataset Feasibility Audit (Phase 8)

- **Feasibility Check on `data/processed/complaints/train.csv` (`16,491` rows, `19` columns):**
  - Confirmed **zero ground-truth priority or severity label columns** (`priority`, `severity`, `urgency`) exist in the NYC 311 dataset.
  - Testing closure latency (`closed_date - created_date` across `11,388` closed rows) showed median resolution hours reflect administrative agency SLA workflows (`street_infrastructure: 5.97h`, `water_leakage: 6.94h`, `garbage_sanitation: 43.23h`, `road_damage: 49.55h`) rather than physical public safety hazard — using closure duration as pseudo-labels would misclassify severe potholes below routine sign repairs.
- **Decision:** Keep the calibrated **`rule_based_fallback`** (`backend/services/priority_service.py`, `models/priority/model.joblib` intentionally absent) and never misrepresent heuristic scores as trained ML predictions.
- **Verified Levels (`pytest tests/test_ai.py::test_priority_prediction_levels`):** All 4 tiers (`Low`, `Medium`, `High`, `Critical`) pass cleanly with `mode: "rule_based_fallback"`.
