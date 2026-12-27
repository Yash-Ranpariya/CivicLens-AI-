# CivicLens AI — Dataset Version Comparison (`v1` vs `v2`)

**Post-Creation Training Status:** `garbage_v2` has been trained (`YOLO11s`, `30` epochs) and promoted after beating the `v1` baseline on the untouched `test` split (`0.1914 -> 0.2272 mAP@50`). `pothole_v2` is validated and ready, with training deferred until Windows `C:` free disk/commit headroom is freed. (`water_leakage` was left untouched per Option 1 scope.)

---

## 1. Garbage Detection: `garbage_fixed` (`v1`) vs `garbage_v2` (`v2`)

| Metric | `garbage_fixed` (`v1`, `data_oversampled.yaml`) | `garbage_v2` (`v2`, `data.yaml`) | Change |
|---|---|---|---|
| **Train Images** | `1,051` unique (`1,202` repeated lines) | **`3,814`** (`1,049` full + `2,321` `2×2` tiles + `444` minority flips) | `+2,763` physically diverse frames (`-2` near-dups) |
| **Train Boxes** | `3,292` unique (`3,971` weighted) | **`10,157`** real/tiled boxes | **`3.09×` boxes** |
| **Small Boxes `< 0.25%` Area (`train`)** | `43.56%` | **`37.65%`** (`6,333` boxes `>= 0.25%` vs `1,858` before) | **`3.41×` more well-scaled boxes** |
| **Boxes `>= 16×16 px` at `640px` (`train`)** | `2,104` (`63.91%`) | **`7,097` (`69.87%`)** | **`3.37×` more spatially resolved boxes** |
| **`styrofoam_foam` / `glass` Train Boxes** | `98` / `165` | **`377` / `613`** | **`+284.7%` / `+271.5%`** |
| **Class Imbalance (`max / min` boxes)** | `5.81×` base (`3.35×` repeated lines) | **`3.83×`** real distinct frames/crops | Stronger true sample diversity |
| **EXIF Orientation Handling** | `560` photos relied on EXIF `Orientation=6` | **Physically baked upright** in `train` + `val` | Zero EXIF ambiguity |
| **Val Split (`images / boxes`)** | `224` / `734` | `224` / `734` (upright) | Preserved identically |
| **Test Split (`images / boxes`)** | `225` / `758` | `225` / `758` (**`225/225` SHA256 identical**) | **100% Untouched** |

---

## 2. Pothole / Road Damage: `road_damage` (`v1`) vs `pothole_v2` (`v2`)

| Metric | `road_damage` (`v1`) | `pothole_v2` (`v2`) | Change |
|---|---|---|---|
| **Train Images** | `21,634` | **`18,801`** (`14,533` pos + `1,976` clean empty + `2,292` sharp `D40` augs) | Trimmed noise & boosted `D40` |
| **Empty Background Ratio (`train`)** | **`31.20%` (`6,750` empty)** *(58.2% India)* | **`10.51%` (`1,976` sharp glare-free empty)** | **`-20.69%` excess empty dilution** |
| **Train `D40` (Pothole) Boxes & Images** | `4,417` boxes (`14.17%`) / `2,504` imgs | **`8,434` boxes (`22.81%`) / `4,744` imgs** | **`+90.9%` `D40` boxes (`+89.5%` imgs)** |
| **Class Imbalance (`max / min` boxes)** | `2.81×` (`D00` vs `D40`) | **`1.76×`** (`D00` vs `D10/D40`) | Balanced class gradients |
| **Blurry Dashcams Removed (`train` `<30`)** | `127–134` blurry frames present | **`0` in `train`** *(127 removed)* | Eliminated defocus false-neg noise |
| **Same-Class Duplicate Boxes (`train`)** | `3` stacked `IoU >= 0.85` pairs | **`0`** (`3` removed) | Clean NMS / localization targets |
| **Cross-Split `dHash <= 4` Leaks (`train↔val/test`)** | `166` (`100` `train-val`, `66` `train-test`) | **`0` (`0` `train-val`, `0` `train-test`)** | **Zero train leakage** |
| **Val Split (`images / boxes`)** | `4,356` / `6,403` | `4,356` / `6,403` | Preserved cleanly |
| **Test Split (`images / boxes`)** | `4,233` / `6,199` | `4,233` / `6,199` (**`4,233/4,233` SHA256 identical**) | **100% Untouched** |

---

## 3. Baseline vs Post-`v2` Model Reference
- **Garbage:** Promoted `garbage_v2` (`YOLO11s`, `19,152,794` B) -> **`0.2272 mAP@50`**, `P=0.2799`, `R=0.2911`, `F1=0.2854`, `mAP@50-95=0.1477` vs `v1` `YOLO11n` `0.1914 mAP@50` (`+0.0358`, `+18.7%` relative) on the identical untouched `225`-image test split; `v1` weights backed up at `models/garbage/best_v1_yolo11n_backup.pt`.
- **Pothole:** Active baseline `models/pothole/best.pt` (`YOLO11n`, `0.5091 mAP@50`) preserved; `pothole_v2` training awaits `~2–4 GB` of additional Windows `C:` disk/commit headroom.
- **Water Leakage:** Active upgraded `models/water_leakage/best.pt` (`YOLO11s`, `0.8885 mAP@50`) preserved.
