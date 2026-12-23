# Garbage & Solid Waste Reporting Guide

## Supported Waste & Litter Classes
CivicLens AI includes a YOLOv11n waste detection model (`models/garbage/best.pt`) trained on the cleaned 10-class TACO solid waste dataset:
- `plastic_bag_wrapper`
- `plastic_bottle`
- `plastic_container_utensil`
- `cap_lid_tab`
- `metal_can`
- `paper_cardboard`
- `glass`
- `styrofoam_foam`
- `cigarette`
- `other_litter`

## How to Submit Effective Waste Complaints
1. Select **Solid Waste & Garbage (`garbage`)** when reporting overflowing municipal bins, roadside dumping, blocked storm drains with trash, or uncollected commercial refuse.
2. Include nearby landmark details (street name, ward, crossroad) in the location form so sanitation crews can locate the site without delay.
3. If multiple waste items or piles appear in one photo, YOLOv11n logs every detected region alongside confidence percentages.
4. Avoid blurry close-ups where background context is invisible; frame the full bin or waste accumulation clearly.
