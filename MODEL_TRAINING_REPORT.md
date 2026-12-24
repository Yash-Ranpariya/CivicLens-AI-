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
| **A. Pothole / Road Damage** | [configs/train_pothole.yaml](configs/train_pothole.yaml) | `road_damage` (RDD2022, `4` classes) | `yolo11n.pt` | `12 / 12` | [models/pothole/best.pt](models/pothole/best.pt) | `5,505,946` B |
| **B. Garbage Detection** | [configs/train_garbage.yaml](configs/train_garbage.yaml) | `garbage_fixed` (TACO fixed, `10` classes) | `yolo11n.pt` | `46 / 50` *(early stopped, `patience=10`)* | [models/garbage/best.pt](models/garbage/best.pt) | `5,483,354` B |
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

## 4. Model B — Garbage Detection (`garbage`)

- **Dataset Splits (`data/processed/garbage_fixed/data_oversampled.yaml`):** `1,051` base train images (`1,202` oversampled train entries, `3,292` base boxes) / `224` val (`734` boxes) / `225` test (`758` boxes) across `10` consolidated waste classes.
- **Hyperparameters:** `imgsz=640`, `batch=12`, `amp=True`, `epochs=50`, `patience=10`, `mosaic=1.0`, `mixup=0.15`, `degrees=10.0`, `scale=0.5`, `close_mosaic=10`, `seed=42`.
- **Training Progression (`models/garbage/results.csv`):**
  - Epoch 1: `train/box=1.6776`, `train/cls=5.4756`, `val/box=1.5428`, `val/cls=5.6229`, `val mAP@50=0.0602`, `val mAP@50-95=0.0380`
  - Epoch 25: `train/box=1.4062`, `train/cls=1.9254`, `val/box=1.6204`, `val/cls=2.3059`, `val mAP@50=0.2391`, `val mAP@50-95=0.1448`
  - Epoch 36 *(best)*: `train/box=1.3563`, `train/cls=1.6503`, `val/box=1.5221`, `val/cls=2.2355`, `val mAP@50=0.2512`, `val mAP@50-95=0.1626`
  - Epoch 46 *(early stopped)*: `train/box=1.1385`, `train/cls=1.1228`, `val/box=1.5329`, `val/cls=2.2472`, `val mAP@50=0.2446`, `val mAP@50-95=0.1582`
- **Charts:** [training_loss_curves.png](models/garbage/training_loss_curves.png), [validation_metrics_curves.png](models/garbage/validation_metrics_curves.png), [results.png](models/garbage/results.png).

---

## 5. Model C — Water Leakage Detection (`water_leakage`)

- **Dataset Splits (`data/processed/water_leakage/data.yaml`):** `2,487` train (`4,485` boxes) / `491` val (`925` boxes) / `457` test (`884` boxes), `1` class (`'0'`).
- **v1 Baseline (`yolo11n`, 25 epochs, backed up to `models/water_leakage/best_yolo11n_v1_backup.pt`):** `val mAP@50=0.8531`, `test P=0.9149`, `R=0.7873`, `F1=0.8464`, `mAP@50=0.8683`, `mAP@50-95=0.7158`.
- **v2 Upgraded Production Weights (`yolo11s`, 45 epochs, promoted to `models/water_leakage/best.pt`):** `imgsz=640`, `batch=6`, `amp=True`, `epochs=45`, `patience=10`, `optimizer=AdamW`, `lr0=0.0012`, `cos_lr=True`, `mosaic=1.0`, `copy_paste=0.15`, `erasing=0.2`, `degrees=5.0`, `scale=0.5`, `close_mosaic=8`, `seed=42`.
- **v2 Validation & Test Improvement:** `val mAP@50=0.8815`, `val mAP@50-95=0.7469`; held-out **`test P=0.9570` (`+4.21%`)**, **`R=0.8100` (`+2.27%`)**, **`F1=0.8774` (`+3.10%`)**, **`mAP@50=0.8885` (`+0.0202`)**, **`mAP@50-95=0.7656` (`+0.0498`)**.
- **Charts:** [training_loss_curves.png](models/water_leakage/training_loss_curves.png), [validation_metrics_curves.png](models/water_leakage/validation_metrics_curves.png), [results.png](models/water_leakage/results.png).

---

## 6. Iterative Re-Training Experiments (Garbage & Pothole — Kept Best Baselines)

- **Garbage (`YOLO11s`, 36 epochs, `erasing=0.0`, `copy_paste=0.2`):** Precision rose from `0.2287` → `0.2588` and F1 rose `0.2435` → `0.2526`, while test `mAP@50` plateaued at `0.1882` vs baseline `0.1914` (`43.6%` micro-boxes `<0.25%` area). Baseline `models/garbage/best.pt` (`0.1914`) preserved.
- **Pothole (`YOLO11n` low-LR non-mosaic polish):** Re-training from `best.pt` resets optimizer EMA states (`EP3 test mAP@50 = 0.5040` vs Epoch-12 baseline `0.5091`). Baseline `models/pothole/best.pt` (`0.5091`) preserved; multi-hour `YOLO11s` full re-training on `21,634` RDD2022 images should use [notebooks/CivicLens_Colab_Training.ipynb](notebooks/CivicLens_Colab_Training.ipynb).
