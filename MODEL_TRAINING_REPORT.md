# CivicLens AI — Model Training Report (Phase 3)

**Report Date:** `2026-12-22`  
**Workspace:** `c:\Users\yashr\Downloads\civil`  
**Audit Gate:** Every trained model used a dataset verified **READY** in [DATASET_AUDIT_REPORT.md](DATASET_AUDIT_REPORT.md) and [validation_report.json](data/metadata/validation_report.json).

---

## 1. Environment & Compute Hardware

- **Virtual Environment:** `.venv/` (Python `3.11.2`)
- **Deep Learning Stack:** PyTorch `2.14.1+cu126`, Torchvision `0.29.1+cu126`, Ultralytics `8.4.182`, OpenCV, NumPy, Pandas, Matplotlib
- **GPU Used:** `NVIDIA GeForce RTX 3050 Laptop GPU` (`4096 MiB` / `4.0 GB` VRAM, CUDA Driver `12.7`)
  - *Storage Note:* CUDA `torch` and `torchvision` (`cu126`) were installed onto `D:\civiclens_cuda_pkgs` and wired via `.venv\Lib\site-packages\00_cuda_d.pth` to preserve `C:\` disk space.
  - *Windows Pagefile Note:* `workers=0` prevented PyTorch DataLoader workers from duplicating CUDA DLL commit size.
- **Fallback Support:** [scripts/train_yolo.py](scripts/train_yolo.py) auto-detects CUDA vs CPU, and [notebooks/CivicLens_Colab_Training.ipynb](notebooks/CivicLens_Colab_Training.ipynb) provides Google Colab GPU training support.

---

## 2. All-Model Training Summary

| Model Task | Config | Dataset Key | Base Weights | Epochs Completed / Configured | Best Weights (`best.pt`) | Size |
|---|---|---|---|---:|---|---:|
| **A. Pothole / Road Damage** | [configs/train_pothole.yaml](configs/train_pothole.yaml) | `road_damage` (RDD2022, `4` classes; `pothole_v2` ready) | `yolo11n.pt` | `12 / 12` | [models/pothole/best.pt](models/pothole/best.pt) | `5,505,946` B |
| **B. Garbage Detection** | [scripts/train_v2_models.py](scripts/train_v2_models.py) *(v2 promoted)* | `garbage_v2` (TACO cleaned + tiled, `10` classes) | `yolo11s.pt` *(v1 `yolo11n` backed up)* | `30 / 30` *(v2 promoted)* | [models/garbage/best.pt](models/garbage/best.pt) | `19,152,794` B |
| **C. Water Leakage Detection** | [configs/train_water_leakage.yaml](configs/train_water_leakage.yaml) *(upgraded v2)* | `water_leakage` (Roboflow v1, `1` class) | `yolo11s.pt` *(v1 `yolo11n` backed up)* | `45 / 45` *(v2 promoted)* | [models/water_leakage/best.pt](models/water_leakage/best.pt) | `19,176,666` B |

---

## 3. Model A — Pothole / Road Damage (`pothole`)

- **Dataset Splits (`data/processed/road_damage/data.yaml`):** `21,634` train (`31,171` boxes) / `4,356` val (`6,403` boxes) / `4,233` test (`6,199` boxes).
- **Hyperparameters:** `imgsz=640`, `batch=12`, `amp=True`, `patience=4`, `close_mosaic=3`, `seed=42`, `AdamW`.
- **Loss & Metric Progression (`models/pothole/results.csv`):**
  - Epoch 1: `train/box=2.1316`, `train/cls=3.2364`, `val/box=2.2070`, `val/cls=2.9805`, `val mAP@50=0.1518`, `val mAP@50-95=0.0534`
  - Epoch 6: `train/box=1.8551`, `train/cls=2.2560`, `val/box=1.9264`, `val/cls=2.2862`, `val mAP@50=0.3326`, `val mAP@50-95=0.1511`
  - Epoch 12: `train/box=1.6961`, `train/cls=1.8380`, `val/box=1.7721`, `val/cls=1.8777`, `val mAP@50=0.4895`, `val mAP@50-95=0.2360`
- **Charts:** [training_loss_curves.png](models/pothole/training_loss_curves.png), [validation_metrics_curves.png](models/pothole/validation_metrics_curves.png), [results.png](models/pothole/results.png).

---

## 4. Model B — Garbage Detection (`garbage`, Upgraded `YOLO11s` on `garbage_v2`)

- **v1 Baseline (`garbage_fixed`, `yolo11n.pt`, 46/50 epochs, backed up to `models/garbage/best_v1_yolo11n_backup.pt`):** `val mAP@50=0.2512`, held-out `test P=0.2287`, `R=0.2602`, `F1=0.2435`, `mAP@50=0.1914`, `mAP@50-95=0.1193`.
- **v2 Upgraded Production Weights (`garbage_v2`, `yolo11s.pt`, 30/30 epochs, promoted to `models/garbage/best.pt`):**
  - **Dataset Splits (`data/processed/garbage_v2/data.yaml`):** `3,814` train images (`10,157` boxes including `2×2` tiling and minority flips) / `224` val (`734` boxes) / `225` untouched `SHA256`-identical `test` (`758` boxes) across `10` waste classes.
  - **Hyperparameters ([scripts/train_v2_models.py](scripts/train_v2_models.py)):** `imgsz=640`, `batch=6`, `amp=True`, `epochs=30`, `patience=8`, `optimizer=AdamW`, `lr0=0.0012`, `cos_lr=True`, `mosaic=0.8`, `copy_paste=0.2`, `erasing=0.0`, `degrees=8.0`, `scale=0.5`, `close_mosaic=6`, `seed=42`.
  - **Training Progression (`models/garbage/results.csv`):**
    - Epoch 1: `train/box=1.5522`, `train/cls=3.1698`, `val/box=1.7767`, `val/cls=4.2243`, `val mAP@50=0.0499`, `val mAP@50-95=0.0280`
    - Epoch 15: `train/box=1.2834`, `train/cls=2.0617`, `val/box=1.5583`, `val/cls=2.3328`, `val mAP@50=0.2128`, `val mAP@50-95=0.1359`
    - Epoch 28 *(peak val mAP@50)*: `train/box=1.0708`, `train/cls=1.3847`, `val/box=1.4678`, `val/cls=2.0997`, `val mAP@50=0.2716`, `val mAP@50-95=0.1739`
    - Epoch 30: `train/box=1.0638`, `train/cls=1.3650`, `val/box=1.4695`, `val/cls=2.1094`, `val mAP@50=0.2709`, `val mAP@50-95=0.1737`
  - **Held-Out Test Improvement (`225` identical `test` images):** **`P=0.2799` (`+0.0512`)**, **`R=0.2911` (`+0.0309`)**, **`F1=0.2854` (`+0.0419`)**, **`mAP@50=0.2272` (`+0.0358`, `+18.7%` relative)**, **`mAP@50-95=0.1477` (`+0.0284`)**.
- **Charts:** [results.png](models/garbage/results.png), [BoxF1_curve.png](models/garbage/BoxF1_curve.png), [BoxPR_curve.png](models/garbage/BoxPR_curve.png), [test_BoxPR_curve.png](models/garbage/test_BoxPR_curve.png).

---

## 5. Model C — Water Leakage Detection (`water_leakage`)

- **Dataset Splits (`data/processed/water_leakage/data.yaml`):** `2,487` train (`4,485` boxes) / `491` val (`925` boxes) / `457` test (`884` boxes), `1` class (`'0'`).
- **v1 Baseline (`yolo11n`, 25 epochs, backed up to `models/water_leakage/best_yolo11n_v1_backup.pt`):** `val mAP@50=0.8531`, `test P=0.9149`, `R=0.7873`, `F1=0.8464`, `mAP@50=0.8683`, `mAP@50-95=0.7158`.
- **v2 Upgraded Production Weights (`yolo11s`, 45 epochs, promoted to `models/water_leakage/best.pt`):** `imgsz=640`, `batch=6`, `amp=True`, `epochs=45`, `patience=10`, `optimizer=AdamW`, `lr0=0.0012`, `cos_lr=True`, `mosaic=1.0`, `copy_paste=0.15`, `erasing=0.2`, `degrees=5.0`, `scale=0.5`, `close_mosaic=8`, `seed=42`.
- **v2 Validation & Test Improvement:** `val mAP@50=0.8815`, `val mAP@50-95=0.7469`; held-out **`test P=0.9570` (`+4.21%`)**, **`R=0.8100` (`+2.27%`)**, **`F1=0.8774` (`+3.10%`)**, **`mAP@50=0.8885` (`+0.0202`)**, **`mAP@50-95=0.7656` (`+0.0498`)**.
- **Charts:** [training_loss_curves.png](models/water_leakage/training_loss_curves.png), [validation_metrics_curves.png](models/water_leakage/validation_metrics_curves.png), [results.png](models/water_leakage/results.png).

---

## 6. Iterative & v2 Dataset Training Status

- **Garbage (`garbage_v2` `YOLO11s`, 30 epochs — PROMOTED):** Tiling + EXIF normalization + minority augmentation in `garbage_v2` lifted held-out test `mAP@50` from `0.1914` → **`0.2272`** (`+18.7%` relative), Precision `0.2287` → **`0.2799`**, Recall `0.2602` → **`0.2911`**. Earlier `garbage_fixed` (`v1`) `YOLO11s` trials (`0.1417` and `0.1882`) were skipped/replaced cleanly once `garbage_v2` beat the baseline.
- **Pothole (`pothole_v2` — DATASET VALIDATED, TRAINING DEFERRED ON HOST COMMIT LIMIT):** `data/processed/pothole_v2` (`18,801` train / `4,356` val / `4,233` untouched test) is validated with `0` leaks and `0` corrupt labels. Full GPU fine-tuning on this host requires freeing `~2–4 GB` of `C:` disk space (`0.09 GB` currently free, blocking pagefile expansion beyond `27.98 GB` commit) and background app memory (`~4.67 GB` idle commit available); baseline `models/pothole/best.pt` (`0.5091` test `mAP@50`) remains preserved and active. For cloud/unconstrained GPU training, use [notebooks/CivicLens_Colab_Training.ipynb](notebooks/CivicLens_Colab_Training.ipynb).
