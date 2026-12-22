# Dataset Licenses & Attribution — CivicLens AI

All third-party datasets retain their original licenses and attribution requirements. No third-party license is overwritten or removed.

---

## 1. RDD2022 – Road Damage Dataset
- **Official Repository:** https://github.com/sekilab/RoadDamageDetector
- **Challenge / Data Page:** https://crddc2022.sekilab.global/data/
- **Figshare DOI / Record:** https://figshare.com/articles/dataset/RDD2022_-_The_multi-national_Road_Damage_Dataset_released_through_CRDDC_2022/21431547
- **License:** Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0), per `sekilab/RoadDamageDetector`
- **Attribution / Citation:**
  > Arya, D., Maeda, H., Ghosh, S. K., Toshniwal, D., & Sekimoto, Y. (2022). *RDD2022: A multi-national image dataset for automatic Road Damage Detection.* Crowdsensing-based Road Damage Detection Challenge (CRDDC'2022).
  > Maeda, H., Sekimoto, Y., Seto, T., Kashiyama, T., & Omata, H. (2018). *Road Damage Detection and Classification Using Deep Neural Networks with Smartphone Images.* Computer-Aided Civil and Infrastructure Engineering.

---

## 2. TACO – Trash Annotations in Context
- **Zenodo Record:** https://zenodo.org/records/3587843 (DOI: `10.5281/zenodo.3587843`)
- **Official Repository:** https://github.com/pedropro/TACO
- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0)
- **Attribution / Citation:**
  > Proença, P. F., & Simões, P. (2020). *TACO: Trash Annotations in Context for Litter Detection.* arXiv preprint arXiv:2003.06975.

---

## 3. Water Leakage Detection
- **Source:** https://universe.roboflow.com/water-leakage-detection/water-leakage/dataset/1
- **License:** Subject to the dataset license published on Roboflow Universe (`water-leakage-detection/water-leakage/dataset/1`, downloaded via official Roboflow API). Check the downloaded `README.roboflow.txt` / `data.yaml` upon authenticated download for exact license metadata.
- **Attribution:** Roboflow Universe — `water-leakage-detection/water-leakage` (Version 1).

---

## 4. NYC 311 Service Requests (2020 to Present)
- **Portal URL:** https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9
- **API Docs:** https://dev.socrata.com/foundry/data.cityofnewyork.us/erm2-nwe9
- **License:** NYC Open Data Terms of Use (Public open government data provided by the City of New York; see https://opendata.cityofnewyork.us/overview/#termsofuse).
- **Attribution:** City of New York — Department of Information Technology & Telecommunications / NYC 311.

---

## 5. Custom Pune / Maharashtra Field Data & Synthetic Complaints
- **`data/custom/`:** Reserved exclusively for **authentic** Pune / Maharashtra civic photographs and verified PMC/PCMC/civic complaints collected during field validation. Never mix synthetic data here.
- **`data/synthetic/complaints/`:** Reserved exclusively for explicitly labeled synthetic / augmented complaint records (e.g., for testing multilingual Marathi/Hindi/English NLP routing). Synthetic records must always carry `is_synthetic=true` and must never be reported as real-world complaints.
