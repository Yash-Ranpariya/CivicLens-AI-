# Road Damage & Pothole Reporting Guide

## Supported Road Surface Defect Classes
CivicLens AI uses a dedicated YOLOv11n detector trained on the RDD2022 multi-country road benchmark (`models/pothole/best.pt`) covering four road damage classes:
- **D00 (Longitudinal Crack):** Cracks running parallel to the traffic direction along the asphalt lane.
- **D10 (Transverse Crack):** Cracks running perpendicular across the pavement width.
- **D20 (Alligator Crack):** Interconnected fatigue cracking resembling alligator skin patterns, indicating structural base distress.
- **D40 (Pothole):** Open cavities, depressions, or dislodged pavement patches posing direct wheel/vehicle hazards.

## Photo Evidence Best Practices
1. Capture the damaged road section in clear daylight from roughly 2–4 meters back so surrounding lane markings or curb context remain visible.
2. Accepted formats are `.jpg`, `.jpeg`, `.png`, and `.webp` up to `10 MB`.
3. Enable browser GPS permission or click the OpenStreetMap canvas in the Report Complaint screen to record exact `latitude` and `longitude` coordinates.
4. On the **Report a Civic Issue** screen, the AI category suggestion is advisory—always confirm the **User-Confirmed Category** (`road_damage`) before final submission.

## Safety Note for Residents
Do not step into moving traffic lanes to photograph a pothole. Capture photographs from the sidewalk or shoulder safely.
