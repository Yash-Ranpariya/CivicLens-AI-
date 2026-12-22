# Model Cards — CivicLens AI Vision Detection Suite

All three CivicLens AI vision models use `YOLO11n` (`~2.59M` parameters, `6.4` GFLOPs, `~5.5 MB` weights) fine-tuned independently on audited, leak-free datasets using PyTorch `2.14.1+cu126` and Ultralytics `8.4.182` on an NVIDIA GeForce RTX 3050 Laptop GPU (`4 GB` VRAM).

---

## 1. Road Damage / Pothole Detector (`models/pothole/best.pt`)
- **Classes (`4`):** `D00` (Longitudinal Crack), `D10` (Transverse Crack), `D20` (Alligator Crack), `D40` (Pothole).
- **Dataset:** RDD2022 (`CC BY-SA 4.0`, 6 countries: Japan, India, US, Czech, China_Drone, China_MotorBike; `21,634` train / `4,356` val / `4,233` test).
- **Test Metrics (`4,233` images):** Precision `0.5654` | Recall `0.4895` | F1 `0.5247` | mAP@50 `0.5091` | mAP@50-95 `0.2512` (`4.6 ms/img`).
- **Limitations:** Trained `12` epochs locally (losses still improving at Epoch 12); `D40` pothole recall (`0.3296`) is lower than cracks (`0.51–0.57`) and benefits from longer GPU/Colab training + local Pune road samples.

---

## 2. Garbage / Litter Detector (`models/garbage/best.pt`)
- **Classes (`10` consolidated from TACO `59` non-zero classes):** `plastic_bag_wrapper`, `plastic_bottle`, `plastic_container_utensil`, `cap_lid_tab`, `metal_can`, `paper_cardboard`, `glass`, `styrofoam_foam`, `cigarette`, `other_litter`. (`Plastified paper bag` removed due to `0` raw instances; full mapping in `data/metadata/garbage_class_mapping.json`.)
- **Dataset:** TACO fixed (`data/processed/garbage_fixed/`, Zenodo `CC BY 4.0`, codebase `MIT`, per-image `ODbL`/`CC`; `1,051` train / `224` val / `225` test).
- **Test Metrics (`225` images):** Precision `0.2428` | Recall `0.2513` | F1 `0.2470` | mAP@50 `0.1930` | mAP@50-95 `0.1207` (`6.0 ms/img`). Strongest on `plastic_bottle` (`mAP@50=0.4768`) and `plastic_bag_wrapper` (`0.3012`).
- **Limitations:** Small dataset (`1,051` train images); tiny objects like `cigarette` (`mAP@50=0.0223`) and densely clustered `Broken glass` shards (`test` `glass` boxes all inside 1 image -> `0.0015`) degrade at `640×640`. Recommend `imgsz=960+` or `YOLO11s` + Pune street-garbage fine-tuning.

---

## 3. Water Leakage Detector (`models/water_leakage/best.pt`)
- **Classes (`1`):** `'0'` (water leakage / spill; mapped under `task="water_leakage"` in `CivicLensPredictor`).
- **Dataset:** Roboflow Universe `water-leakage-detection/water-leakage` v1 (`CC BY 4.0`; `2,487` train / `491` val / `457` test grouped by `2,783` dHash clusters).
- **Test Metrics (`457` images):** Precision `0.9149` | Recall `0.7873` | F1 `0.8464` | mAP@50 `0.8683` | mAP@50-95 `0.7158` (`4.8 ms/img`).
- **Limitations:** Roboflow source images are pre-stretched to `640×640` and predominantly depict indoor/surface spills; field validation on Pune outdoor burst pipes, road puddles vs active leaks, and shadows is recommended before production alerting.

---

## Intended Use & Safety Notice
- **Intended Use:** Assisted civic issue triage and bounding-box pre-labeling via `inference.CivicLensPredictor`.
- **Out-of-Scope:** Autonomous driving, structural safety certification, or unreviewed enforcement actions without human verification.
