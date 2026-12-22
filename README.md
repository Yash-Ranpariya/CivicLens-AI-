# CivicLens AI — Dataset Collection, Preparation & Validation Pipeline

CivicLens AI is an AI/ML + Full Stack civic infrastructure monitoring platform covering **Road Damage**, **Garbage / Litter**, **Water Leakage**, and **Municipal 311 Complaints**.

> **Note:** Model training is intentionally deferred until dataset collection, preparation, validation, and reporting are complete.

## Workspace Structure

```text
data/
  raw/
    road_damage/       # RDD2022 raw archives, XMLs, and official metadata
    garbage/           # TACO Zenodo archive and COCO annotations
    water_leakage/     # Roboflow YOLOv8 water leakage export
    complaints/        # NYC 311 filtered raw JSON/CSV sample
  processed/
    road_damage/       # YOLO format + leak-free train/val/test splits
    garbage/           # YOLO format + leak-free train/val/test splits
    water_leakage/     # YOLO format + leak-free train/val/test splits
    complaints/        # Cleaned & stratified train/val/test CSV/JSONL
  custom/              # Authentic Pune / Maharashtra field photos & verified complaints
  synthetic/
    complaints/        # Explicitly labeled synthetic test complaints (is_synthetic=true)
  metadata/
    dataset_sources.json
    download_log.json
    dataset_stats.json
    validation_report.json
    licenses.md
scripts/
  common.py
  download_datasets.py
  prepare_datasets.py
  validate_datasets.py
DATASET_REPORT.md
requirements.txt
```

## Quickstart

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Set authentication environment variables (required for Roboflow Water Leakage dataset; optional for NYC 311):
   ```bash
   # Required for Water Leakage Detection (Roboflow Universe)
   set ROBOFLOW_API_KEY=your_roboflow_api_key

   # Optional higher rate limit for NYC Open Data Socrata API
   set NYC_APP_TOKEN=your_nyc_app_token
   ```

3. Run automated download, preparation, and validation:
   ```bash
   python scripts/download_datasets.py
   python scripts/prepare_datasets.py
   python scripts/validate_datasets.py
   ```

See [DATASET_REPORT.md](DATASET_REPORT.md) and [data/metadata/licenses.md](data/metadata/licenses.md) for dataset statistics, licenses, attribution, and manual setup notes.
