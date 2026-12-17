import sys, os, time, duckdb
import geopandas as gpd
import pandas as pd
import numpy as np
import libpysal as lps
from esda.moran import Moran
from spreg import ML_Error, ML_Lag
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import adjusted_rand_score

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import get_config

cfg = get_config()
p_path = cfg.ookla_parquet.replace('\\', '/')
con = duckdb.connect()

gdf_kab = gpd.read_file(cfg.polygon_file)
gdf_kab['kode_bps'] = gdf_kab['province_id'].astype(str).str.zfill(2) + gdf_kab['kabkot_id'].astype(str).str.zfill(2)
gdf_kab['kode_prov'] = gdf_kab['province_id'].astype(int)
gdf_kab['kabkot_id_num'] = gdf_kab['kabkot_id'].astype(int)
gdf_kab['is_kota'] = (gdf_kab['kabkot_id_num'] >= 71).astype(int)
gdf_kab['tipe_daerah'] = np.where(gdf_kab['is_kota'] == 1, 'Kota', 'Kabupaten')

gdf_kab_clean = gdf_kab[['kode_bps', 'kode_prov', 'name', 'prov_name', 'is_kota', 'tipe_daerah', 'geometry']].copy()
gdf_kab_metric = gdf_kab_clean.to_crs(epsg=3857)

# Fungsi untuk menjalankan pipeline dari spatial join dengan ambang jarak pesisir tertentu
def run_coastal_experiment(coastal_dist_m):
    print(f"\n=======================================================")
    print(f"EXPERIMENT COASTAL FALLBACK: {coastal_dist_m / 1000.0} KM")
    print(f"=======================================================")
    
    yearly_results = []
    years = [2020, 2021, 2022, 2023, 2024, 2025]
    
    for yr in years:
        df_yr = con.execute(f"SELECT * FROM '{p_path}' WHERE tahun = {yr}").df()
        pts = gpd.GeoDataFrame(df_yr, geometry=gpd.points_from_xy(df_yr.longitude, df_yr.latitude), crs="EPSG:4326")
        pts['pt_id'] = np.arange(len(pts))

        j_within = gpd.sjoin(pts, gdf_kab_clean[['kode_bps', 'geometry']], predicate='within', how='inner').drop_duplicates(subset=['pt_id'])
        matched_within_idx = set(j_within['pt_id'])
        pts_unmatched = pts[~pts['pt_id'].isin(matched_within_idx)].copy()

        if len(pts_unmatched) > 0:
            pts_unm_m = pts_unmatched.to_crs(epsg=3857)
            j_coastal = gpd.sjoin_nearest(
                pts_unm_m,
                gdf_kab_metric[['kode_bps', 'geometry']],
                how='inner',
                max_distance=float(coastal_dist_m),
                distance_col='dist_m'
            ).drop_duplicates(subset=['pt_id'])
            cols_join = [c for c in j_within.columns if c in j_coastal.columns and c != 'geometry']
            valid_pts = pd.concat([pd.DataFrame(j_within[cols_join]), pd.DataFrame(j_coastal[cols_join])], ignore_index=True)
        else:
            cols_join = [c for c in j_within.columns if c != 'geometry']
            valid_pts = pd.DataFrame(j_within[cols_join])

        valid_pts['w_d'] = valid_pts['mean_download_kbps'] * valid_pts['total_tests']
        valid_pts['w_u'] = valid_pts['mean_upload_kbps'] * valid_pts['total_tests']
        valid_pts['w_l'] = valid_pts['mean_latency_ms'] * valid_pts['total_tests']

        agg_yr = valid_pts.groupby('kode_bps').agg(
            sum_w_d=('w_d', 'sum'),
            sum_w_u=('w_u', 'sum'),
            sum_w_l=('w_l', 'sum'),
            total_tests=('total_tests', 'sum')
        ).reset_index()

        agg_yr['download_mbps'] = (agg_yr['sum_w_d'] / agg_yr['total_tests'] / 1000.0).round(2)
        agg_yr['upload_mbps'] = (agg_yr['sum_w_u'] / agg_yr['total_tests'] / 1000.0).round(2)
        agg_yr['latency_ms'] = (agg_yr['sum_w_l'] / agg_yr['total_tests']).round(2)
        agg_yr['tahun'] = yr
        agg_yr['tests'] = agg_yr['total_tests'].fillna(0).astype(int)

        merged_yr = gdf_kab_clean[['kode_bps', 'name']].merge(agg_yr, on='kode_bps', how='left')
        merged_yr['tahun'] = yr
        merged_yr['tests'] = merged_yr['tests'].fillna(0).astype(int)
        yearly_results.append(merged_yr)

    df_all_yr = pd.concat(yearly_results, ignore_index=True)
    valid_yr = df_all_yr[df_all_yr['tests'] >= 30].copy()

    agg_equal = valid_yr.groupby('kode_bps').agg(
        download_mbps=('download_mbps', 'mean'),
        upload_mbps=('upload_mbps', 'mean'),
        latency_ms=('latency_ms', 'mean'),
        tests_total=('tests', 'sum')
    ).reset_index()

    df_res = gdf_kab_clean.merge(agg_equal, on='kode_bps', how='left')
    df_res = df_res[df_res['kode_bps'] != '7412'].copy().reset_index(drop=True)

    df_res['ln_download'] = np.log(df_res['download_mbps'])
    df_res['ln_upload'] = np.log(df_res['upload_mbps'])
    df_res['ln_latency'] = np.log(df_res['latency_ms'])
    df_res['ln_tests'] = np.log(df_res['tests_total'] + 1.0)

    # 1. Cek nilai Kota Batam & Bintan (perbatasan Singapura/Johor)
    batam_row = df_res[df_res['kode_bps'] == '2171'].iloc[0] # Kota Batam
    bintan_row = df_res[df_res['kode_bps'] == '2101'].iloc[0] # Bintan
    print(f"   -> Kota Batam (2171) Unduh: {batam_row['download_mbps']:.2f} Mbps, Tests: {batam_row['tests_total']:,}")
    print(f"   -> Bintan (2101) Unduh: {bintan_row['download_mbps']:.2f} Mbps, Tests: {bintan_row['tests_total']:,}")

    # 2. Moran's I
    df_sp_m = df_res.to_crs(epsg=3857)
    coords_m = np.column_stack((df_sp_m.geometry.centroid.x, df_sp_m.geometry.centroid.y))
    w_knn5 = lps.weights.KNN.from_array(coords_m, k=5)
    w_knn5.transform = 'r'

    np.random.seed(cfg.seed)
    mi = Moran(df_res['ln_download'].values, w_knn5, permutations=9999)
    print(f"   -> Moran's I: {mi.I:.4f} (Z = {mi.z_norm:.3f}, p = {mi.p_sim})")

    # 3. K-Means
    X_scaled = StandardScaler().fit_transform(df_res[['ln_download', 'ln_upload', 'ln_latency']].values)
    km = KMeans(n_clusters=3, random_state=cfg.seed, n_init=25)
    labels = km.fit_predict(X_scaled)
    df_res['cluster'] = labels

    # 4. SEM Model A
    y_A = df_res['ln_download'].values.reshape(-1, 1)
    X_A = df_res[['ln_upload', 'ln_latency', 'ln_tests']].values
    sem_model = ML_Error(y_A, X_A, w=w_knn5)
    lambda_val = float(sem_model.lam)
    aic_val = 2.0 * len(sem_model.betas) - 2.0 * sem_model.logll
    print(f"   -> SEM Lambda: {lambda_val:.4f}, AIC: {aic_val:.2f}")

    return {
        "coastal_km": coastal_dist_m / 1000.0,
        "batam_download": round(float(batam_row['download_mbps']), 2),
        "batam_tests": int(batam_row['tests_total']),
        "moran_i": round(float(mi.I), 4),
        "moran_z": round(float(mi.z_norm), 3),
        "sem_lambda": round(lambda_val, 4),
        "sem_aic": round(aic_val, 2),
        "cluster_counts": pd.Series(labels).value_counts().to_dict(),
        "labels": labels
    }

# Jalankan komparasi 10 km (utama), 25 km, dan 50 km
res_10 = run_coastal_experiment(10000.0)
res_25 = run_coastal_experiment(25000.0)
res_50 = run_coastal_experiment(50000.0)

# Komparasi ARI klaster
ari_10_25 = adjusted_rand_score(res_10['labels'], res_25['labels'])
ari_10_50 = adjusted_rand_score(res_10['labels'], res_50['labels'])

records = [
    {
        "Fallback Pesisir": "10 km (Utama)",
        "Unduh Batam (Mbps)": res_10['batam_download'],
        "Total Tes Batam": f"{res_10['batam_tests']:,}",
        "Moran's I": res_10['moran_i'],
        "SEM Lambda": res_10['sem_lambda'],
        "SEM AIC": res_10['sem_aic'],
        "Stabilitas Klaster (ARI vs 10km)": 1.000
    },
    {
        "Fallback Pesisir": "25 km (Sensitivitas)",
        "Unduh Batam (Mbps)": res_25['batam_download'],
        "Total Tes Batam": f"{res_25['batam_tests']:,}",
        "Moran's I": res_25['moran_i'],
        "SEM Lambda": res_25['sem_lambda'],
        "SEM AIC": res_25['sem_aic'],
        "Stabilitas Klaster (ARI vs 10km)": round(ari_10_25, 4)
    },
    {
        "Fallback Pesisir": "50 km (Sensitivitas)",
        "Unduh Batam (Mbps)": res_50['batam_download'],
        "Total Tes Batam": f"{res_50['batam_tests']:,}",
        "Moran's I": res_50['moran_i'],
        "SEM Lambda": res_50['sem_lambda'],
        "SEM AIC": res_50['sem_aic'],
        "Stabilitas Klaster (ARI vs 10km)": round(ari_10_50, 4)
    }
]

df_comp = pd.DataFrame(records)
out_comp = os.path.join(cfg.output_dir, "tabel_sensitivitas_jarak_pesisir.csv")
df_comp.to_csv(out_comp, index=False)
print("\n=======================================================")
print("TABEL KOMPARASI SENSITIVITAS JARAK PESISIR (10, 25, 50 KM):")
print("=======================================================")
print(df_comp.to_string(index=False))
