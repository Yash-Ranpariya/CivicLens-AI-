# Water Leakage & Drainage Reporting Guide

## Scope of Water Leakage Detection
CivicLens AI uses a specialized YOLOv11n model (`models/water_leakage/best.pt`) fine-tuned to detect standing surface water, leaking supply valves, and visible water leakage areas.

## Reporting Water & Pipeline Issues
1. Use category **Water Leakage (`water_leakage`)** for burst water mains, leaking roadside hydrants, continuous valve seepage, or pooled water damaging road sub-base.
2. For broken storm grates, missing manhole covers, or damaged streetlights without active water leakage, use **Street Infrastructure (`street_infrastructure`)**.
3. In the description, state clearly if water supply pressure is affected, whether drinking water is being wasted continuously, or if flooding is near a school, hospital, or busy intersection—these signals contribute directly to higher priority scoring.

## Field Safety Notice
Stay clear of deep standing water near exposed power poles or electrical junction boxes while taking evidence photos.
