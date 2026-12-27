# CivicLens AI — Model Accuracy Diagnosis (Phase 5 Forensic Analysis)

**Evaluated Models (No weights altered):**
1. **Garbage (`models/garbage/best.pt`, `YOLO11n`):** Held-out `test mAP@50 = 0.1914` (`0.1930` in `evaluation_test.json`)
2. **Pothole / Road Damage (`models/pothole/best.pt`, `YOLO11n`):** Held-out `test mAP@50 = 0.5091`
3. **Water Leakage (`models/water_leakage/best.pt`, `YOLO11s`):** Held-out `test mAP@50 = 0.8885` (`P = 0.9570`, `R = 0.8100`, `F1 = 0.8774`, `mAP@50-95 = 0.7656`)

---

## 1. Garbage Model (`YOLO11n`, `mAP@50 = 0.1914`) — Exact Diagnosis

### Per-Class Held-Out Test Metrics & Confusion Breakdown (`models/garbage/evaluation_test.json` & [test_confusion_matrix_normalized.png](file:///c:/Users/yashr/Downloads/civil/models/garbage/test_confusion_matrix_normalized.png))

| Class | Test Imgs / Boxes | `test <0.25%` Area (`<16px@640`) | Precision | Recall | `mAP@50` | Missed as `background` | Top Wrong Class Confusions |
|---|---:|---:|---:|---:|---:|---:|---|
| `plastic_bottle` | `35` / `51` | `27.45%` (`21.57%`) | `0.3688` | `0.5294` | **`0.4768`** | `8%` | `paper_cardboard` (`18%`), `metal_can` (`14%`), `plastic_container` (`12%`) |
| `plastic_bag_wrapper` | `88` / `142` | `19.01%` (`10.56%`) | `0.3804` | `0.3873` | **`0.3012`** | `11%` | `plastic_container` (`12%`), `paper_cardboard` (`12%`), `other_litter` (`11%`) |
| `metal_can` | `32` / `56` | `17.86%` (`14.29%`) | `0.3572` | `0.4464` | **`0.2908`** | `12%` | `paper_cardboard` (`16%`), `glass` (`12%`), `plastic_bag` (`11%`) |
| `paper_cardboard` | `47` / `76` | `14.47%` (`10.53%`) | `0.2616` | `0.4211` | **`0.2863`** | `11%` | `plastic_bag` (`18%`), `cap_lid_tab` (`12%`), `plastic_container` (`11%`) |
| `cap_lid_tab` | `54` / `73` | `64.38%` (`58.90%`) | `0.3196` | `0.3014` | **`0.2470`** | **`37%`** | `other_litter` (`12%`), `cigarette` (`7%`) |
| `plastic_container_utensil` | `61` / `98` | `48.98%` (`40.82%`) | `0.2977` | `0.1735` | **`0.1665`** | **`29%`** | `other_litter` (`9%`), `cigarette` (`9%`), `plastic_bag` (`7%`) |
| `styrofoam_foam` | `15` / `21` | `33.33%` (`28.57%`) | `0.1862` | `0.1429` | **`0.0825`** | `14%` | `metal_can` (`19%`), `plastic_bag` (`14%`), `paper_cardboard` (`14%`) |
| `other_litter` | `28` / `86` | **`83.72%` (`79.07%`)** | `0.1459` | `0.0814` | **`0.0545`** | **`47%`** | `background` + spread across `plastic_bag` (`9%`), `glass` (`7%`) |
| `cigarette` | `27` / `102` | **`98.04%` (`96.08%`)** | `0.1107` | `0.0294` | **`0.0223`** | **`67%`** | `other_litter` (`10%`), `glass` (`7%`) |
| `glass` | **`1` / `53`** | **`94.34%` (`92.45%`)** | **`0.0000`** | **`0.0000`** | **`0.0015`** | **`53%`** | **`cigarette` (`25%`)** (tiny glint shards vs butts!) |

### Root-Cause Separation (`Confirmed` vs `Suspected`)
- **Confirmed:**
  1. **Small-object scale extinction:** Classes where `>60%` of test boxes are `<16px` at `640px` (`cigarette` `96%`, `glass` `92%`, `other_litter` `79%`, `cap_lid_tab` `59%`) fail directly from `background` miss rates (`37%–67%`). Even a 36-epoch `YOLO11s` run with `erasing=0.0` only shifted Precision (`0.2287 -> 0.2588`) and plateaued at `0.1882 mAP@50`.
  2. **Broken `test` stratification (`glass`):** `53/53` `glass` test annotations lie inside **`1` single photo** (`images_with_class=1`), making `test glass AP` statistically degenerate.
  3. **Severe dataset insufficiency (`1,051` base images across 10 classes):** `styrofoam_foam` (`70` train images), `glass` (`83`), and `metal_can` (`172`) lack enough appearance diversity for fine-grained material discrimination, causing heavy material confusion (e.g., `plastic_bottle` confused with `paper_cardboard` `18%` / `metal_can` `14%`, `styrofoam_foam` confused with `metal_can` `19%`).
  4. **Background clutter (`19%` false positives to `cigarette`, `18%` to `other_litter`, `14%` to `plastic_bag`):** Sand, dry weeds, pebbles, and twigs trigger high background false alarms (`class_9_other_litter.jpg`, `class_8_cigarette.jpg`).
- **Suspected:** Domain shift between TACO macro indoor photos (`batch_1_000056_id14.jpg` hand-held bottle) and outdoor municipal garbage heaps lowers real-world Pune street generalization even below `0.1914`.

---

## 2. Pothole / Road Damage Model (`YOLO11n`, `mAP@50 = 0.5091`) — Exact Diagnosis

### Per-Class Held-Out Test Performance & Confusion Matrix ([evaluation_test.json](file:///c:/Users/yashr/Downloads/civil/models/pothole/evaluation_test.json) & [test_confusion_matrix_normalized.png](file:///c:/Users/yashr/Downloads/civil/models/pothole/test_confusion_matrix_normalized.png))

| Class | Meaning | Train Share (`Boxes`) | Train Med Area (`<0.25%`) | Test `P` / `R` / **`mAP@50`** | Top Confusion & Background Leakage |
|---|---|---:|---:|---|---|
| `D20` | Alligator Crack | `23.27%` (`7,254`) | `8.70%` (`0.11%`) | `0.6333` / `0.5451` / **`0.6021`** | `16%` predicted as `D00`, `23%` background FP |
| `D00` | Longitudinal Crack | `39.86%` (`12,425`) | `1.89%` (`4.36%`) | `0.5775` / `0.5709` / **`0.5720`** | `14%` predicted `D10`, `14%` `D20`, `35%` background FP |
| `D10` | Transverse Crack | `22.70%` (`7,075`) | `1.22%` (`3.82%`) | `0.5186` / `0.5124` / **`0.5118`** | `15%` predicted `D00`, `24%` background FP |
| **`D40`** | **Pothole** | **`14.17%` (`4,417`)** | **`0.60%` (`21.39%`)** | `0.5321` / **`0.3296`** / **`0.3503`** | **`18%` confused as `D20`**, `8%` missed completely (`2×–4×` worse miss rate than cracks), `18%` bg FP |

### Root-Cause Separation (`Confirmed` vs `Suspected`)
- **Confirmed:**
  1. **`D40` Scarcity & Small Scale:** Only `11.6%` (`2,504 / 21,634`) of train images contain `D40` potholes, and `21.39%` of `D40` boxes occupy `< 0.25%` of frame area, yielding poor `D40` Recall (`0.3296`).
  2. **Overlap & Crack–Pothole Ambiguity:** `D00 ↔ D20` overlap `118` times and `D20 ↔ D40` overlap `40` times in ground truth—matching the `18%` `D40 -> D20` confusion and `16%` `D20 -> D00` confusion on test.
  3. **Extreme Empty-Background Ratio (`31.0%`) & Country Bias:** `9,371` of `30,223` images have empty `.txt` labels, concentrated in `India` (`58.2%` empty yet holding `52.4%` of all `D40` boxes!) and `Czech` (`62.1%` empty), vs `United_States` (`0%` empty, `6,747` `D00` vs `135` `D40`). Meanwhile `background` triggers high FPs (`0.35` `D00`, `0.24` `D10`, `0.23` `D20`, `0.18` `D40`).
  4. **Under-Converged Local 12-Epoch `YOLO11n` Budget + Dashcam Blur:** Original `YOLO11n` hit epoch `12/12` on `21,634` images while validation `mAP@50` was still rising (`0.1518 -> 0.3326 -> 0.4895`), compounded by `222` blurry dashcam images (`India_India_006523.jpg`) and `13,284` edge-clipped boxes (`30.35%`).
- **Suspected:** Cross-country annotation inconsistency (`India` records only `68` `D10` cracks across `7,706` images vs Japan's `3,979`) teaches conflicting negative priors for transverse cracks/potholes depending on road asphalt color.

---

## 3. Water Leakage Model (`YOLO11s`, `mAP@50 = 0.8885`) — Generalization & Caveats

- **Why Accuracy Is High (`P = 0.9570`, `R = 0.8100`, `mAP@50 = 0.8885`):**
  1. Single binary class (`'0'`), zero empty labels, large unobstructed targets (`median area 12.26%–14.05%`, `51.3%` in `10–50%` range), and uniform `640×640` input.
- **Confirmed Generalization Risks (Why `0.8885` Overstates Unseen Real-World Performance):**
  1. **Severe Split Leakage Across All 3 Splits:** `237` shared video/web source stems (`100` `train–val`, `98` `train–test`, `83` `val–test`) and `34` `dHash <= 4` near-duplicate pairs mean `val`/`test` include rotated or adjacent `.mp4` frames from the exact same scenes in `train` (visually verified in `val_batch0_pred.jpg`, e.g., `test_90_mp4-12` tabletop & `74_mp4` motorbike puddle).
  2. **Lighting & Background Coverage:** Dataset spans dark (`110` `<55`), normal, and bright/overexposed (`91` `>205`) frames, **but** `90` watermarked stock photos (`istockphoto`, `shutterstock`, `dreamstime`) and `108` screenshots introduce clean cyan/white studio backgrounds absent on real Indian roads.
  3. **Camera Angle & Scale Coverage:** Mixes top-down indoor tile leaks, 90°-rotated Roboflow augmentations, and close-up floor puddles (`lt_1pct`: `407` small drip boxes vs `gt_50pct`: `374` large flood boxes), whereas distant street-level pipe-burst photography in rainy/wet shadow conditions is underrepresented (`< 5` real Indian street leak series observed).
- **Operational Guidance:** Preserve `models/water_leakage/best.pt` (`0.8885 mAP@50`), as it performs strongly on clear spills/leaks, while validating future field accuracy against a dedicated un-leaked Pune street validation set (`data/custom/water_leakage/`).
