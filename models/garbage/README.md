# Garbage Detection Model (`models/garbage/`)

**Status:** Trained & Evaluated (`best.pt` verified on `data/processed/garbage_fixed/`).

- **Weights:** `models/garbage/best.pt` (`5,483,354` B, `YOLO11n`, `10` consolidated classes)
- **Test Evaluation (`225` images, `758` boxes):** `P=0.2428`, `R=0.2513`, `F1=0.2470`, `mAP@50=0.1930`, `mAP@50-95=0.1207`
- See `MODEL_TRAINING_REPORT.md`, `MODEL_EVALUATION_REPORT.md`, and `GARBAGE_DATASET_FIX_REPORT.md` for full metrics and diagnostics.
