# Spatial Analysis of Broadband Performance in Indonesia (2020–2025)

This repository contains the replication scripts, supporting geospatial and socioeconomic datasets, and empirical output tables for the research article:

> **Spatial Analysis of Broadband Performance in Indonesia Using K-Means, Composite LISA, and Spatial Econometrics: An Empirical Study of 513 Regencies/Cities (2020–2025)**  
> Elmo Ferdiansyah, Endah Setyowati  
> *Telecommunication Systems, Universitas Pendidikan Indonesia, Bandung, Indonesia*

---

## 1. Repository Structure

```text
.
├── README.md
├── requirements.txt
├── .gitignore
├── proses/
│   ├── config.py                         # Central CLI configuration & dynamic path resolver
│   ├── pipeline_utama_riset.py           # Main pipeline (aggregation, K-Means, LISA, DiD, SDM/SEM/SLM)
│   ├── analisis_tambahan_did.py          # Supplemental DiD, Wild Cluster Bootstrap & event-study checks
│   ├── build_bps_kabkota_dataset.py      # Preprocessing script for BPS regency/city macro indicators
│   ├── sensitivitas_jarak_pesisir.py     # Maritime boundary masking & coastal fallback sensitivity analysis
│   └── data/
│       ├── data_bps_kabkota_2025.csv             # Regency/city socioeconomic indicators (BPS)
│       ├── peta_indonesia_514_kabkota.geojson    # Administrative polygons (514 regencies/cities)
│       ├── peta_indonesia_38_provinsi.json       # Provincial boundaries (38 provinces)
│       ├── foreign_mask_neighbors.geojson        # Neighboring-country polygons for maritime masking
│       └── foreign_countries.geojson             # Extended foreign boundary reference polygons
└── hasil/
    ├── kabkota_2020.csv ... kabkota_2025.csv     # Annual aggregated regency/city panel datasets
    ├── hasil_prapemrosesan_kabkota.csv           # Preprocessed 513-regency cross-sectional dataset
    ├── hasil_kmeans_kabkota.csv                  # K-Means cluster assignments (K = 3)
    ├── hasil_lisa_kabkota.csv                    # Univariate LISA spatial cluster outputs
    ├── hasil_lisa_komposit_kabkota.csv           # PCA-weighted Composite LISA outputs (FDR-corrected)
    ├── tabel_*.csv                               # All empirical, diagnostic, and robustness tables
    ├── Tabel_Hasil_Penelitian_Lengkap.xlsx       # Consolidated Excel workbook of research tables
    ├── results.json                              # Canonical numerical summary output
    ├── run_manifest.json                         # Pipeline execution manifest
    ├── fig1_research_workflow_en.png             # Research workflow diagram
    ├── gambar_1_peta_download.png                # National download speed spatial map
    └── gambar_7_peta_kmeans.png                  # K-Means spatial typology map
```

---

## 2. Data Sources

* **Fixed Broadband Telemetry (Raw Input):** Raw quarterly tile files (24 quarters, Q1 2020–Q4 2025; ~84.66 million terrestrial fixed broadband tests after filtering) are publicly available from [Ookla Open Data (Speedtest by Ookla Global Fixed and Mobile Network Performance Map Tiles)](https://github.com/teamookla/ookla-open-data). Due to GitHub file size limits, raw Parquet tiles (`ookla_indonesia_2020_2025.parquet`) are not hosted here; instead, all processed annual regency/city panels (`hasil/kabkota_2020.csv`–`kabkota_2025.csv`) and analytical outputs are provided directly in `hasil/`.
* **Macro Socioeconomic Indicators:** Compiled from official publications of Statistics Indonesia (*Badan Pusat Statistik*, BPS), stored in `proses/data/data_bps_kabkota_2025.csv`.
* **Administrative & Maritime Boundaries:** Indonesian regency/city and provincial polygons along with neighboring-country masking geometries are stored in `proses/data/`.

---

## 3. Computing Environment & Installation

* **Python Version:** Python 3.10 – 3.13 (tested on Python 3.13.7 x64).
* Install all required dependencies:

```bash
pip install -r requirements.txt
```

| Package | Tested Version | Primary Role |
|---|---|---|
| `spreg` | 1.9.1 | Spatial econometric estimation (OLS, SLX, SLM, SEM, SDM) |
| `libpysal` | 4.15.0 | Spatial weights matrices *W* (k-NN, Queen, Distance Band) |
| `esda` | 2.10.0 | Global Moran's *I* and Composite LISA |
| `geopandas` | 1.2.0 | Administrative polygon spatial joins & geometric masking |
| `duckdb` | 1.5.6 | Large-scale Ookla tile aggregation (24 quarters) |
| `scikit-learn` | 1.9.1 | K-Means clustering, Silhouette, CH, DB, Bootstrap ARI |
| `statsmodels` | 0.15.0 | Two-Way Fixed Effects DiD, Event-Study, Cluster-Robust SE |

---

## 4. How to Run

### Standard Execution (Default Relative Paths)
Place `ookla_indonesia_2020_2025.parquet` in the repository root (or specify its path via `--ookla-parquet`), then run:

```bash
python proses/pipeline_utama_riset.py
```

### Custom CLI Arguments
```bash
python proses/pipeline_utama_riset.py \
  --base-dir . \
  --output-dir ./hasil \
  --ookla-parquet ./ookla_indonesia_2020_2025.parquet \
  --polygon-file ./proses/data/peta_indonesia_514_kabkota.geojson \
  --foreign-mask ./proses/data/foreign_mask_neighbors.geojson \
  --bps-kabkota ./proses/data/data_bps_kabkota_2025.csv \
  --seed 42
```

### Supplemental Analyses
```bash
python proses/analisis_tambahan_did.py
python proses/sensitivitas_jarak_pesisir.py
```

---

## 5. Reproducibility Guarantees

All stochastic procedures are deterministically locked at `seed = 42`:
* **K-Means & Bootstrap ARI (50 subsamples at 80%):** Silhouette = `0.4296`, Bootstrap ARI = `0.9742`.
* **Global Moran's *I* & Composite LISA (9,999 permutations, BH-FDR):** Identifies 33 hotspots (Java–Bali–Nusa Tenggara) and 20 coldspots (18 in Papua, 2 in Central Sulawesi).
* **Spatial Residual Diagnostics (9,999 permutations):** Filtered SEM residual `p = 0.0500`, Restricted SDM residual `p = 0.1650`, SDM residual `p = 0.0960`.
* **LeSage–Pace Impact Simulation (1,000 draws):** Stable 95% confidence intervals across all six *W* specifications.

Canonical output checksum for [`hasil/results.json`](./hasil/results.json):
```text
SHA-256: e608f0a370b6dc163bdec41b3faa225354e6f02ebc1f29bd4db31bfa87523e04
```

---

## 6. License

Code in this repository is released under the MIT License. Derived datasets remain subject to the original terms of Ookla Open Data (CC BY-NC-SA 4.0) and Statistics Indonesia (BPS).
