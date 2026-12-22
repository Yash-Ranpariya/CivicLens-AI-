# Custom Pune / Maharashtra Civic Dataset

This directory is reserved **exclusively for real-world, verified data** collected in Pune / Maharashtra (e.g., PMC / PCMC wards, Pune Municipal Corporation civic zones).

## Strict Data Integrity Rules
1. **No fabricated images:** Do not place AI-generated or scraped stock photos here claiming them to be field photographs.
2. **No synthetic complaints here:** Any synthetic or LLM-generated test complaints belong strictly in `data/synthetic/complaints/`.
3. **Privacy:** Blur human faces and vehicle license plates before committing or training.
4. **Metadata:** Record capture ward/locality, date, device, and consent/source in a local manifest.

## Subfolders
- `road_damage/images/` & `road_damage/labels/` — YOLO-format labels (`D00`, `D10`, `D20`, `D40`)
- `garbage/images/` & `garbage/labels/` — YOLO-format litter/dumping labels
- `water_leakage/images/` & `water_leakage/labels/` — YOLO-format pipe/road water leak labels
- `complaints/` — Verified civic complaint records using `pune_complaints_template.csv`
