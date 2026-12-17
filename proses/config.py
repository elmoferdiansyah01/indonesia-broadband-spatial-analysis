# -*- coding: utf-8 -*-
"""
Konfigurasi Sentral Pipeline Riset Broadband 513 Kabupaten/Kota
Mendukung deteksi path dinamis dan argumen CLI tanpa hardcoding path Windows absolut,
setelah 1 kabupaten (7412 - Konawe Kepulauan) dikeluarkan secara struktural karena
ketiadaan observasi pengujian pada 24 kuartal (2020-2025).
"""

import os
import argparse

# Deteksi root direktori proyek secara dinamis:
# Jika file ini berada di dalam subdirektori (misal proses/ atau proses/gabung/),
# arahkan ke direktori basis proyek.
_current_dir = os.path.dirname(os.path.abspath(__file__))
if os.path.basename(_current_dir) == "gabung":
    BASE_DIR = os.path.abspath(os.path.join(_current_dir, "..", ".."))
elif os.path.basename(_current_dir) == "proses":
    BASE_DIR = os.path.abspath(os.path.join(_current_dir, ".."))
else:
    BASE_DIR = _current_dir

def _find_candidate_file(candidates):
    """Mencari file yang ada dari daftar kandidat path relatif/absolut."""
    for c in candidates:
        if c and os.path.exists(c):
            return os.path.abspath(c)
    return candidates[0] if candidates else ""

def get_config(args=None):
    parser = argparse.ArgumentParser(
        description="Pipeline Riset Broadband 513 Kabupaten/Kota Indonesia (Reproducibility Suite)"
    )
    
    # Default paths ditentukan relatif terhadap BASE_DIR
    default_output = os.path.join(BASE_DIR, "hasil")
    default_polygon = _find_candidate_file([
        os.path.join(BASE_DIR, "proses", "data", "peta_indonesia_514_kabkota.geojson"),
        os.path.join(BASE_DIR, "proses", "peta_indonesia_514_kabkota.geojson"),
        os.path.join(BASE_DIR, "peta_indonesia_514_kabkota.geojson"),
        os.path.join(BASE_DIR, "peta_indonesia_514_kabkota.json")
    ])
    default_foreign = _find_candidate_file([
        os.path.join(BASE_DIR, "proses", "data", "foreign_mask_neighbors.geojson"),
        os.path.join(BASE_DIR, "proses", "foreign_mask_neighbors.geojson"),
        os.path.join(BASE_DIR, "foreign_mask_neighbors.geojson"),
        os.path.join(BASE_DIR, "foreign_countries.geojson")
    ])
    default_bps = _find_candidate_file([
        os.path.join(BASE_DIR, "proses", "data", "data_bps_kabkota_2025.csv"),
        os.path.join(BASE_DIR, "proses", "data_bps_kabkota_2025.csv"),
        os.path.join(BASE_DIR, "data_bps_kabkota_2025.csv"),
        os.path.join(BASE_DIR, "..", "Dataset", "2025", "data_bps_kabkota_2025.csv")
    ])
    default_parquet = _find_candidate_file([
        os.path.join(BASE_DIR, "ookla_indonesia_2020_2025.parquet"),
        os.path.join(BASE_DIR, "proses", "ookla_indonesia_2020_2025.parquet"),
        os.path.join(BASE_DIR, "..", "jurnal1", "hasil", "ookla_indonesia_2020_2025.parquet")
    ])
    
    parser.add_argument("--base-dir", default=BASE_DIR, help="Direktori basis proyek riset")
    parser.add_argument("--output-dir", default=default_output, help="Direktori penyimpanan hasil output")
    parser.add_argument("--polygon-file", default=default_polygon, help="Path GeoJSON batas poligon kabupaten/kota BPS")
    parser.add_argument("--foreign-mask", default=default_foreign, help="Path GeoJSON mask batas negara tetangga")
    parser.add_argument("--bps-kabkota", default=default_bps, help="CSV data BPS indikator makro kabupaten/kota 2025")
    parser.add_argument("--ookla-parquet", default=default_parquet, help="Dataset Ookla Parquet 24 Kuartal (2020-2025)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed untuk inferensi stokastik (default: 42)")
    parser.add_argument("--min-tests-year", type=int, default=30, help="Ambang minimum pengujian per kab-tahun untuk equal-weighting")
    
    cfg, _ = parser.parse_known_args(args)
    os.makedirs(cfg.output_dir, exist_ok=True)
    return cfg

if __name__ == "__main__":
    cfg = get_config()
    print("Konfigurasi Pipeline 513 Kab/Kota:")
    for k, v in vars(cfg).items():
        print(f"  {k}: {v}")
