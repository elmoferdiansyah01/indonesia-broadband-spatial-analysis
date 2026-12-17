#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
analisis_tambahan_did.py
========================
Skrip pelengkap pipeline_utama_riset.py (TIDAK mengubah pipeline). Membaca berkas
kabkota_2020.csv ... kabkota_2025.csv di folder `hasil`, merekonstruksi panel DiD yang
sama dengan pipeline (klaster K-Means pra-2023, ambang tes >= 30), lalu menjalankan:

  1. Daftar 10 daerah perlakuan + provinsi + jumlah tes per tahun
  2. Konsentrasi provinsi grup perlakuan
  3. Inferensi yang benar untuk sedikit klaster:
       - p-value normal, p-value t(G-1)
       - Wild Cluster Bootstrap (WCR, bobot Webb) pada tingkat provinsi
       - Randomization inference (permutasi penugasan perlakuan)
  4. Uji pra-tren per tahun + uji gabungan (Wald) dengan bootstrap + diagnostik kovarians
     (menjelaskan mengapa F = 862,651 tidak dapat dipercaya)
  5. Uji risiko regresi ke rata-rata / seleksi:
       - DiD dengan kontrol terpadan (nearest-neighbor pada fitur pra-periode)
       - Placebo seleksi: 10 daerah kontrol dengan latensi pra-periode tertinggi
       - Placebo waktu (pura-pura intervensi 2022 / 2023)
       - DiD tanpa 2021, dan panel seimbang 2021-2025
  6. Daerah yang keluar dari panel (513 -> 507) beserta alasannya, dan alasan 2020 hilang
  7. Deskriptif perlakuan vs kontrol per tahun dengan basis yang SAMA dengan DiD
  8. Pengecekan reproduksi terhadap statsmodels (hasil pipeline)

Jalankan (PowerShell):
    python analisis_tambahan_did.py --dir "C:\\File Penelitian\\jurnal2\\hasil"

Opsi cepat untuk uji coba:  --B 499 --nperm 500
Semua keluaran: tabel_tambahan_*.csv dan ringkasan_analisis_tambahan.md di folder --out
(default: sama dengan --dir).
"""
import argparse
import os
import sys
import warnings

import numpy as np
import pandas as pd
from scipy import stats
from scipy.spatial.distance import cdist
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")

EXPECTED = dict(n_obs=2939, n_kab=507, n_treat=10, n_ctrl=497)
PRE_YEARS_ES = [2021, 2022]          # 2020 tidak ada utk grup perlakuan (tes < 30)
POST_YEARS_ES = [2024, 2025]
LOG = []                             # baris untuk ringkasan .md


def say(msg=""):
    print(msg)
    LOG.append(msg)


# ----------------------------------------------------------------------------------------
# 1. Data & panel (replika langkah pipeline)
# ----------------------------------------------------------------------------------------
def load_raw(d):
    need = ["kode_bps", "name", "prov_name", "tests", "download_mbps", "upload_mbps", "latency_ms"]
    frames = []
    for yr in range(2020, 2026):
        p = os.path.join(d, f"kabkota_{yr}.csv")
        if not os.path.exists(p):
            sys.exit(f"Berkas tidak ditemukan: {p}")
        df = pd.read_csv(p, dtype={"kode_bps": str})
        miss = [c for c in need if c not in df.columns]
        if miss:
            sys.exit(f"Kolom hilang di {p}: {miss}")
        df["kode_bps"] = df["kode_bps"].str.zfill(4)
        df["tahun"] = yr
        frames.append(df)
    raw = pd.concat(frames, ignore_index=True)
    raw["prov_name"] = raw["prov_name"].astype(str).str.upper().str.strip()
    return raw


def build_panel(raw, min_tests, seed):
    panel = raw[raw["tests"] >= min_tests].copy()
    pre = panel[panel["tahun"] <= 2023]
    unit = pre.groupby("kode_bps").agg(
        download_mbps=("download_mbps", "mean"),
        upload_mbps=("upload_mbps", "mean"),
        latency_ms=("latency_ms", "mean"),
        tests_pre_total=("tests", "sum"),
        n_years_pre=("tahun", "nunique"),
    ).reset_index()
    unit["ln_download"] = np.log(unit["download_mbps"].clip(lower=0.1))
    unit["ln_upload"] = np.log(unit["upload_mbps"].clip(lower=0.1))
    unit["ln_latency"] = np.log(unit["latency_ms"].clip(lower=1.0))
    X = StandardScaler().fit_transform(unit[["ln_download", "ln_upload", "ln_latency"]].values)
    km = KMeans(n_clusters=3, random_state=seed, n_init=50).fit(X)
    unit["cluster_pre"] = km.labels_
    prof = unit.groupby("cluster_pre")["latency_ms"].mean()
    high = prof.idxmax()
    unit["is_treat"] = (unit["cluster_pre"] == high).astype(int)
    unit["tests_pre_mean_per_year"] = unit["tests_pre_total"] / unit["n_years_pre"]

    df = panel.merge(unit[["kode_bps", "is_treat"]], on="kode_bps", how="inner")
    df["ln_download"] = np.log(df["download_mbps"].clip(lower=0.1))
    df["ln_latency"] = np.log(df["latency_ms"].clip(lower=1.0))
    df["ln_tests"] = np.log(df["tests"].clip(lower=1))
    df = df.dropna(subset=["ln_download", "ln_latency", "ln_tests", "kode_bps", "tahun", "prov_name"])
    df = df.reset_index(drop=True)
    set_post(df, 2024)
    return df, unit


def set_post(df, post_year):
    df["post"] = (df["tahun"] >= post_year).astype(int)
    df["treat_post"] = df["is_treat"] * df["post"]
    df["trend"] = df["tahun"] - 2020
    df["treat_trend"] = df["is_treat"] * df["trend"]
    return df


# ----------------------------------------------------------------------------------------
# 2. Mesin estimasi TWFE (Frisch-Waugh) + inferensi
# ----------------------------------------------------------------------------------------
def draw_weights(rng, shape, kind):
    if kind == "rademacher":
        return rng.choice([-1.0, 1.0], size=shape)
    vals = np.array([-np.sqrt(1.5), -1.0, -np.sqrt(0.5), np.sqrt(0.5), 1.0, np.sqrt(1.5)])
    return rng.choice(vals, size=shape)


class TWFE:
    def __init__(self, df):
        self.df = df.reset_index(drop=True)
        self.N = len(self.df)
        self.u, uniq_u = pd.factorize(self.df["kode_bps"])
        self.nU = int(len(uniq_u))
        yc = pd.Categorical(self.df["tahun"]).codes.astype(int)
        nY = int(yc.max()) + 1
        D = np.zeros((self.N, self.nU + nY - 1))
        D[np.arange(self.N), self.u] = 1.0
        for t in range(1, nY):
            D[yc == t, self.nU + t - 1] = 1.0
        U, s, _ = np.linalg.svd(D, full_matrices=False)
        keep = s > s.max() * 1e-10
        self.Q = U[:, keep]
        self.rank = int(keep.sum())
        self.g, uniq_g = pd.factorize(self.df["prov_name"])
        self.G = len(uniq_g)
        self.Ind = np.zeros((self.G, self.N))
        self.Ind[self.g, np.arange(self.N)] = 1.0

    def partial(self, A):
        A = np.asarray(A, float)
        return A - self.Q @ (self.Q.T @ A)

    def _c(self, k):
        return self.G / (self.G - 1) * (self.N - 1) / (self.N - self.rank - k)

    def crv(self, Xt, yt):
        k = Xt.shape[1]
        XtXi = np.linalg.inv(Xt.T @ Xt)
        b = XtXi @ (Xt.T @ yt)
        u = yt - Xt @ b
        S = np.zeros((self.G, k))
        np.add.at(S, self.g, Xt * u[:, None])
        V = XtXi @ (S.T @ S) @ XtXi
        return b, self._c(k) * V

    def wcb_wald(self, yt, Xt, test_idx, B, rng, kind="webb", chunk=400):
        """Wild cluster bootstrap-t (restricted, WCR) untuk koefisien test_idx = 0 (statistik Wald)."""
        k = Xt.shape[1]
        b, V = self.crv(Xt, yt)
        bt = b[test_idx]
        Vt = V[np.ix_(test_idx, test_idx)]
        W = float(bt @ np.linalg.pinv(Vt) @ bt)
        keep = [j for j in range(k) if j not in test_idx]
        if keep:
            Zr = Xt[:, keep]
            fit = Zr @ np.linalg.lstsq(Zr, yt, rcond=None)[0]
        else:
            fit = np.zeros_like(yt)
        e0 = yt - fit
        XtXi = np.linalg.inv(Xt.T @ Xt)
        c = self._c(k)
        Wb, done = [], 0
        while done < B:
            m = min(chunk, B - done)
            w = draw_weights(rng, (self.G, m), kind)
            Y = fit[:, None] + e0[:, None] * w[self.g, :]
            Bs = XtXi @ (Xt.T @ Y)
            Ures = Y - Xt @ Bs
            S = np.stack([self.Ind @ (Xt[:, j, None] * Ures) for j in range(k)], axis=0)  # k,G,m
            meat = np.einsum("jgm,lgm->mjl", S, S)
            Vb = c * np.einsum("ab,mbc,cd->mad", XtXi, meat, XtXi)
            bb = Bs[test_idx, :].T
            Vq = Vb[:, test_idx][:, :, test_idx]
            try:
                sol = np.linalg.solve(Vq, bb[:, :, None])[:, :, 0]
            except np.linalg.LinAlgError:
                sol = np.einsum("mij,mj->mi", np.linalg.pinv(Vq), bb)
            Wb.append(np.einsum("mi,mi->m", bb, sol))
            done += m
        Wb = np.concatenate(Wb)
        return W, float((np.sum(Wb >= W) + 1) / (B + 1))

    def permutation_ri(self, y, post, spec, ln_tests, trend, pool, n_treat, nperm, rng, beta_obs, chunk=250):
        """Randomization inference: acak ulang penugasan n_treat unit dari `pool`."""
        yt = self.partial(y)
        Cf = None
        if spec == "M3":
            Cf = self.partial(ln_tests.reshape(-1, 1))
            yt = yt - Cf @ (np.linalg.pinv(Cf) @ yt)
        betas, done = [], 0
        while done < nperm:
            m = min(chunk, nperm - done)
            tu = np.zeros((self.nU, m))
            for j in range(m):
                tu[rng.choice(pool, size=n_treat, replace=False), j] = 1.0
            X = tu[self.u, :] * post[:, None]
            Xt = self.partial(X)
            if spec == "M2":
                Ct = self.partial(tu[self.u, :] * trend[:, None])
                a = (Xt * Xt).sum(0)
                bb = (Xt * Ct).sum(0)
                d = (Ct * Ct).sum(0)
                ex = Xt.T @ yt
                ec = Ct.T @ yt
                beta = (d * ex - bb * ec) / (a * d - bb * bb)
            else:
                if Cf is not None:
                    Xt = Xt - Cf @ (np.linalg.pinv(Cf) @ Xt)
                beta = (Xt.T @ yt) / (Xt * Xt).sum(0)
            betas.append(beta)
            done += m
        betas = np.concatenate(betas)
        betas = betas[np.isfinite(betas)]
        p = float((np.sum(np.abs(betas) >= abs(beta_obs)) + 1) / (len(betas) + 1))
        return p, float(np.mean(betas)), float(np.std(betas))


def pct(b):
    return (np.exp(b) - 1.0) * 100.0


def model_cols(df, spec):
    if spec == "M1":
        return np.column_stack([df["treat_post"].values.astype(float)])
    if spec == "M2":
        return np.column_stack([df["treat_post"].values.astype(float), df["treat_trend"].values.astype(float)])
    if spec == "M3":
        return np.column_stack([df["treat_post"].values.astype(float), df["ln_tests"].values.astype(float)])
    raise ValueError(spec)


SPEC_NAME = {"M1": "1. TWFE baseline", "M2": "2. TWFE + tren grup", "M3": "3. TWFE + ln_tests"}


def did_row(kelompok, outcome, spec_label, tw, df, b, V, p_wcb=None, p_ri_all=None, p_ri_thin=None):
    se = float(np.sqrt(V[0, 0]))
    t = b[0] / se
    p_norm = 2 * (1 - stats.norm.cdf(abs(t)))
    p_t = 2 * (1 - stats.t.cdf(abs(t), tw.G - 1))
    tc = stats.t.ppf(0.975, tw.G - 1)
    nt = df.loc[df["is_treat"] == 1, "kode_bps"].nunique()
    nc = df.loc[df["is_treat"] == 0, "kode_bps"].nunique()
    ntp = df.loc[df["is_treat"] == 1, "prov_name"].nunique()
    return dict(kelompok=kelompok, outcome=outcome, spesifikasi=spec_label, n_obs=tw.N, n_unit_treat=nt,
                n_unit_kontrol=nc, n_provinsi_treat=ntp, n_klaster=tw.G, beta=round(float(b[0]), 4),
                se_cluster=round(se, 4), t=round(float(t), 3), p_normal=round(float(p_norm), 4),
                p_t_G1=round(float(p_t), 4),
                p_wild_bootstrap=None if p_wcb is None else round(p_wcb, 4),
                p_randomization_semua=None if p_ri_all is None else round(p_ri_all, 4),
                p_randomization_data_tipis=None if p_ri_thin is None else round(p_ri_thin, 4),
                efek_persen=round(float(pct(b[0])), 1),
                ci95_t_persen_bawah=round(float(pct(b[0] - tc * se)), 1),
                ci95_t_persen_atas=round(float(pct(b[0] + tc * se)), 1))


def quick_did(df, outcome, kelompok, label, B, rng, kind, post_year=2024):
    d = df.copy()
    set_post(d, post_year)
    if d["treat_post"].sum() == 0 or d["is_treat"].sum() == 0:
        return None
    tw = TWFE(d)
    X = model_cols(d, "M1")
    Xt, yt = tw.partial(X), tw.partial(d[outcome].values)
    b, V = tw.crv(Xt, yt)
    _, p = tw.wcb_wald(yt, Xt, [0], B, rng, kind)
    return did_row(kelompok, outcome, label, tw, d, b, V, p_wcb=p)


# ----------------------------------------------------------------------------------------
# 3. Event-study + uji pra-tren
# ----------------------------------------------------------------------------------------
def event_study(df, outcome, B, rng, kind, years_pre, label=""):
    d = df.copy()
    cols, names = [], []
    for y in years_pre + POST_YEARS_ES:
        c = (d["is_treat"] * (d["tahun"] == y)).values.astype(float)
        if c.sum() > 0:
            cols.append(c)
            names.append(y)
    tw = TWFE(d)
    X = np.column_stack(cols)
    Xt, yt = tw.partial(X), tw.partial(d[outcome].values)
    b, V = tw.crv(Xt, yt)
    rows = []
    for j, y in enumerate(names):
        se = float(np.sqrt(V[j, j]))
        t = b[j] / se
        _, pw = tw.wcb_wald(yt, Xt, [j], B, rng, kind)
        rows.append(dict(outcome=outcome, varian=label, tahun=y, beta=round(float(b[j]), 4),
                         se_cluster=round(se, 4), t=round(float(t), 3),
                         p_normal=round(float(2 * (1 - stats.norm.cdf(abs(t)))), 4),
                         p_t_G1=round(float(2 * (1 - stats.t.cdf(abs(t), tw.G - 1))), 4),
                         p_wild_bootstrap=round(pw, 4), keterangan="pra" if y < 2024 else "pasca"))
    pre_idx = [j for j, y in enumerate(names) if y < 2024]
    diag = {}
    if pre_idx:
        Vp = V[np.ix_(pre_idx, pre_idx)]
        W, pw = tw.wcb_wald(yt, Xt, pre_idx, B, rng, kind)
        q = len(pre_idx)
        diag = dict(q=q, wald=W, F=W / q, p_F_q_G1=float(1 - stats.f.cdf(W / q, q, tw.G - 1)),
                    p_wild_bootstrap=pw,
                    cond_V=float(np.linalg.cond(Vp)),
                    corr=(np.corrcoef(np.diag(1 / np.sqrt(np.diag(Vp))) @ Vp @ np.diag(1 / np.sqrt(np.diag(Vp))))
                          if q > 1 else None))
        if q > 1:
            sd = np.sqrt(np.diag(Vp))
            diag["corr_pre"] = float((Vp / np.outer(sd, sd))[0, 1])
        rows.append(dict(outcome=outcome, varian=label, tahun="Uji gabungan pra-tren " +
                         "+".join(str(names[j]) for j in pre_idx),
                         beta=None, se_cluster=None, t=None, p_normal=None,
                         p_t_G1=round(diag["p_F_q_G1"], 4), p_wild_bootstrap=round(pw, 4),
                         keterangan=f"Wald={W:.3f}; F={W / q:.3f}; cond(V)={diag['cond_V']:.1e}"))
    return rows, diag


# ----------------------------------------------------------------------------------------
# 4. Program utama
# ----------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Analisis tambahan DiD LEO (inferensi, pra-tren, seleksi, diagnostik).")
    default_hasil = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hasil"))
    ap.add_argument("--dir", default=default_hasil)
    ap.add_argument("--out", default=None)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--min-tests", type=int, default=30)
    ap.add_argument("--B", type=int, default=9999, help="replikasi wild cluster bootstrap")
    ap.add_argument("--nperm", type=int, default=5000, help="jumlah permutasi randomization inference")
    ap.add_argument("--weights", default="webb", choices=["webb", "rademacher"])
    ap.add_argument("--skip-statsmodels", action="store_true")
    a = ap.parse_args()
    out = a.out or a.dir
    os.makedirs(out, exist_ok=True)
    rng = np.random.default_rng(a.seed)

    say("=" * 86)
    say("ANALISIS TAMBAHAN DiD LEO  (B = %d, permutasi = %d, bobot = %s)" % (a.B, a.nperm, a.weights))
    say("=" * 86)

    raw = load_raw(a.dir)
    df, unit = build_panel(raw, a.min_tests, a.seed)
    n_obs, n_kab = len(df), df["kode_bps"].nunique()
    n_t = df.loc[df.is_treat == 1, "kode_bps"].nunique()
    n_c = df.loc[df.is_treat == 0, "kode_bps"].nunique()
    say(f"\n[0] Rekonstruksi panel: N={n_obs}, kab/kota={n_kab}, perlakuan={n_t}, kontrol={n_c}, "
        f"provinsi={df.prov_name.nunique()}")
    if (n_obs, n_kab, n_t, n_c) != (EXPECTED["n_obs"], EXPECTED["n_kab"], EXPECTED["n_treat"], EXPECTED["n_ctrl"]):
        say("    !! PERINGATAN: berbeda dari log pipeline (N=2939, 507, 10, 497). Cek seed, versi scikit-learn, "
            "dan berkas kabkota_*.csv. Hasil di bawah tetap valid untuk panel yang direkonstruksi ini.")
    else:
        say("    OK: identik dengan log pipeline (2939 / 507 / 10 / 497).")

    # ---- [1] Daftar perlakuan & konsentrasi provinsi ------------------------------------
    t_ids = unit.loc[unit.is_treat == 1, "kode_bps"]
    tests_wide = raw.pivot_table(index="kode_bps", columns="tahun", values="tests", aggfunc="sum")
    tests_wide.columns = [f"tes_{c}" for c in tests_wide.columns]
    meta = raw.drop_duplicates("kode_bps")[["kode_bps", "name", "prov_name"]]
    pre_means = df[df.tahun <= 2023].groupby("kode_bps").agg(
        pra_unduh=("download_mbps", "mean"), pra_latensi=("latency_ms", "mean"))
    post_means = df[df.tahun >= 2024].groupby("kode_bps").agg(
        pasca_unduh=("download_mbps", "mean"), pasca_latensi=("latency_ms", "mean"))
    valid_years = df.groupby("kode_bps")["tahun"].apply(lambda s: ",".join(str(x) for x in sorted(s)))
    lst = (meta[meta.kode_bps.isin(t_ids)].merge(tests_wide, on="kode_bps", how="left")
           .merge(pre_means, on="kode_bps", how="left").merge(post_means, on="kode_bps", how="left")
           .merge(valid_years.rename("tahun_valid"), on="kode_bps", how="left").round(2))
    lst.to_csv(os.path.join(out, "tabel_tambahan_daftar_perlakuan.csv"), index=False)
    prov_t = lst.groupby("prov_name").size().sort_values(ascending=False).rename("n_perlakuan").reset_index()
    prov_t.to_csv(os.path.join(out, "tabel_tambahan_konsentrasi_provinsi.csv"), index=False)
    say("\n[1] Daerah perlakuan (%d) :" % len(lst))
    for _, r in lst.iterrows():
        say(f"    {r.kode_bps}  {r['name']:<28} {r.prov_name:<22} tahun valid: {r.tahun_valid}  "
            f"unduh {r.pra_unduh}->{r.pasca_unduh}  latensi {r.pra_latensi}->{r.pasca_latensi}")
    say(f"    Provinsi berisi perlakuan: {len(prov_t)} dari {df.prov_name.nunique()} -> "
        + ", ".join(f"{r.prov_name}({r.n_perlakuan})" for r in prov_t.itertuples()))
    few = len(prov_t) <= 5
    if few:
        say("    !! Perlakuan terkonsentrasi di <=5 klaster. Wild cluster bootstrap bisa tidak andal "
            "(MacKinnon & Webb 2017); utamakan randomization inference & uji placebo.")

    # ---- [6] Daerah yang keluar panel ----------------------------------------------------
    base = raw.drop_duplicates("kode_bps")[["kode_bps", "name", "prov_name"]]
    in_panel = set(df.kode_bps)
    gone = base[~base.kode_bps.isin(in_panel)].copy()
    valid_any = set(raw[raw.tests >= a.min_tests].kode_bps)
    valid_pre = set(raw[(raw.tests >= a.min_tests) & (raw.tahun <= 2023)].kode_bps)

    def why(k):
        if k not in valid_any:
            return "tidak pernah memenuhi ambang tes >= %d pada tahun mana pun" % a.min_tests
        if k not in valid_pre:
            return "tidak ada tahun 2020-2023 yang valid -> klaster pra-intervensi tidak dapat dibentuk"
        return "lainnya (cek NaN pada kolom analisis)"

    gone["alasan"] = gone.kode_bps.map(why)
    gone = gone.merge(tests_wide, on="kode_bps", how="left")
    gone.to_csv(os.path.join(out, "tabel_tambahan_daerah_keluar_panel.csv"), index=False)
    say(f"\n[6] Daerah di data tetapi tidak masuk panel DiD: {len(gone)}")
    for _, r in gone.iterrows():
        say(f"    {r.kode_bps}  {r['name']:<28} {r.prov_name:<22} {r.alasan}")
    exp_obs = n_kab * 6
    say(f"    Panel tidak seimbang: {n_obs} observasi dari maks {exp_obs} ({exp_obs - n_obs} kab/kota-tahun hilang "
        f"karena tes < {a.min_tests}).")
    miss20 = lst[~lst.tahun_valid.str.contains("2020")]
    say(f"    Perlakuan tanpa tahun 2020 valid: {len(miss20)} dari {len(lst)}.")

    # ---- [7] Deskriptif perlakuan vs kontrol (basis sama dengan DiD) ---------------------
    g = df.groupby(["is_treat", "tahun"]).agg(
        n_unit=("kode_bps", "nunique"), median_unduh=("download_mbps", "median"),
        mean_unduh=("download_mbps", "mean"), median_unggah=("upload_mbps", "median"),
        median_latensi=("latency_ms", "median"), mean_latensi=("latency_ms", "mean"),
        total_tes=("tests", "sum"), median_tes_per_unit=("tests", "median")).round(2).reset_index()
    g["kelompok"] = g["is_treat"].map({1: "Perlakuan (klaster pra-2023)", 0: "Kontrol"})
    g.to_csv(os.path.join(out, "tabel_tambahan_deskriptif_perlakuan_vs_kontrol.csv"), index=False)
    say("\n[7] Median pra -> pasca (basis sama dengan DiD, median atas observasi unit-tahun):")
    for lab, val in [("Perlakuan", 1), ("Kontrol", 0)]:
        sub = df[df.is_treat == val]
        pu, qu = sub[sub.post == 0].download_mbps.median(), sub[sub.post == 1].download_mbps.median()
        pl, ql = sub[sub.post == 0].latency_ms.median(), sub[sub.post == 1].latency_ms.median()
        say(f"    {lab:<10} unduh {pu:.2f}->{qu:.2f} ({(qu / pu - 1) * 100:+.1f}%)   "
            f"latensi {pl:.2f}->{ql:.2f} ({(ql / pl - 1) * 100:+.1f}%)")

    # ---- [3] Inferensi DiD utama ---------------------------------------------------------
    say("\n[3] DiD utama dengan inferensi alternatif (klaster = provinsi, G = %d)" % df.prov_name.nunique())
    tw = TWFE(df)
    unit_pos = pd.Series(np.arange(tw.nU), index=pd.factorize(df.kode_bps)[1])
    all_pool = np.arange(tw.nU)
    treat_pos = unit_pos[df.loc[df.is_treat == 1, "kode_bps"].unique()].values
    tmean = unit.set_index("kode_bps")["tests_pre_mean_per_year"]
    thr = tmean.loc[df.loc[df.is_treat == 1, "kode_bps"].unique()].max()
    thin_ids = tmean[(tmean <= thr)].index.intersection(unit_pos.index)
    thin_pool = unit_pos[thin_ids].values
    n_treat_units = len(treat_pos)
    say(f"    Pool RI 'semua' = {len(all_pool)} unit; pool 'data tipis' (rata-rata tes pra-2024/tahun <= "
        f"{thr:.0f}) = {len(thin_pool)} unit")
    rows = []
    post = df["post"].values.astype(float)
    trend = df["trend"].values.astype(float)
    lnt = df["ln_tests"].values.astype(float)
    for outcome in ["ln_download", "ln_latency"]:
        y = df[outcome].values
        yt = tw.partial(y)
        for spec in ["M1", "M2", "M3"]:
            Xt = tw.partial(model_cols(df, spec))
            b, V = tw.crv(Xt, yt)
            _, pw = tw.wcb_wald(yt, Xt, [0], a.B, rng, a.weights)
            p_all, m_all, s_all = tw.permutation_ri(y, post, spec, lnt, trend, all_pool, n_treat_units,
                                                    a.nperm, rng, b[0])
            p_thin = None
            if len(thin_pool) >= 3 * n_treat_units:
                p_thin, _, _ = tw.permutation_ri(y, post, spec, lnt, trend, thin_pool, n_treat_units,
                                                 a.nperm, rng, b[0])
            r = did_row("utama", outcome, SPEC_NAME[spec], tw, df, b, V, pw, p_all, p_thin)
            rows.append(r)
            say(f"    {outcome:<12} {SPEC_NAME[spec]:<20} beta={r['beta']:>8.4f} se={r['se_cluster']:.4f} "
                f"({r['efek_persen']:+.0f}%)  p: normal={r['p_normal']:.4f} t={r['p_t_G1']:.4f} "
                f"WCB={r['p_wild_bootstrap']:.4f} RI={r['p_randomization_semua']:.4f}"
                + ("" if p_thin is None else f" RI-tipis={p_thin:.4f}"))

    # ---- [4] Event-study & pra-tren ------------------------------------------------------
    say("\n[4] Event-study (basis 2023) dan uji pra-tren")
    es_rows = []
    for outcome in ["ln_download", "ln_latency"]:
        r1, dg = event_study(df, outcome, a.B, rng, a.weights, PRE_YEARS_ES, "dasar")
        es_rows += r1
        for r in r1:
            if isinstance(r["tahun"], int):
                say(f"    {outcome:<12} {r['tahun']}  beta={r['beta']:>8.4f} se={r['se_cluster']:.4f} "
                    f"p_t={r['p_t_G1']:.4f} WCB={r['p_wild_bootstrap']:.4f}")
        if dg:
            say(f"    {outcome:<12} gabungan pra-tren: Wald={dg['wald']:.3f}  F={dg['F']:.3f}  p(F)="
                f"{dg['p_F_q_G1']:.4f}  p(WCB)={dg['p_wild_bootstrap']:.4f}  cond(V)={dg['cond_V']:.1e}  "
                f"korelasi antar-koefisien={dg.get('corr_pre', float('nan')):.3f}")
            if dg["cond_V"] > 1e8 or abs(dg.get("corr_pre", 0)) > 0.9:
                say("      !! Koefisien pra-tren sangat berkorelasi / kovarians hampir singular: "
                    "statistik F gabungan tidak dapat dipercaya. JANGAN laporkan F ini.")
            if dg["p_F_q_G1"] < 0.05 and dg["p_wild_bootstrap"] > 0.10:
                say("      !! p(F) signifikan tetapi p(WCB) tidak: uji gabungan berbasis kovarians klaster "
                    "terlalu optimistis dengan sedikit klaster perlakuan. Laporkan koefisien per tahun + p(WCB).")
    r2, _ = event_study(df[df.tahun != 2021], "ln_download", a.B, rng, a.weights, [2022], "tanpa 2021")
    es_rows += r2
    pd.DataFrame(es_rows).to_csv(os.path.join(out, "tabel_tambahan_event_study_inferensi.csv"), index=False)

    # ---- [5] Uji seleksi / regresi ke rata-rata & robustness desain ----------------------
    say("\n[5] Uji seleksi dan robustness desain (spesifikasi baseline M1)")
    rob = []
    for outcome in ["ln_download", "ln_latency"]:
        # 5a. tanpa 2021
        r = quick_did(df[df.tahun != 2021], outcome, "robustness", "tanpa tahun 2021", a.B, rng, a.weights)
        rob.append(r)
        # 5b. panel seimbang 2021-2025
        d2 = df[df.tahun >= 2021]
        full = d2.groupby("kode_bps")["tahun"].nunique()
        d2 = d2[d2.kode_bps.isin(full[full == 5].index)]
        r = quick_did(d2, outcome, "robustness", "panel seimbang 2021-2025", a.B, rng, a.weights)
        if r:
            rob.append(r)
        # 5c. kontrol terpadan (5 tetangga terdekat per unit perlakuan, fitur pra-periode)
        feat = unit[["ln_download", "ln_upload", "ln_latency"]].values
        Z = (feat - feat.mean(0)) / feat.std(0)
        ti = np.where(unit.is_treat.values == 1)[0]
        ci = np.where(unit.is_treat.values == 0)[0]
        dist = cdist(Z[ti], Z[ci])
        nn = np.argsort(dist, axis=1)[:, :5]
        sel_ids = set(unit.kode_bps.values[ci[np.unique(nn)]])
        d3 = df[(df.is_treat == 1) | (df.kode_bps.isin(sel_ids))]
        r = quick_did(d3, outcome, "robustness",
                      f"kontrol terpadan (n={len(sel_ids)}; jarak Euclid terstandar rata-rata {dist[np.arange(len(ti))[:, None], nn].mean():.2f})",
                      a.B, rng, a.weights)
        if r:
            rob.append(r)
        # 5d. placebo seleksi: 10 kontrol dengan latensi pra tertinggi / unduh pra terendah
        ctrl_units = unit[unit.is_treat == 0]
        for lab, picks in [("placebo seleksi: 10 kontrol latensi pra tertinggi",
                            ctrl_units.nlargest(n_treat_units, "latency_ms").kode_bps),
                           ("placebo seleksi: 10 kontrol unduh pra terendah",
                            ctrl_units.nsmallest(n_treat_units, "download_mbps").kode_bps)]:
            d4 = df[df.is_treat == 0].copy()
            d4["is_treat"] = d4.kode_bps.isin(set(picks)).astype(int)
            r = quick_did(d4, outcome, "placebo", lab, a.B, rng, a.weights)
            if r:
                rob.append(r)
        # 5e. placebo waktu (data <= 2023, intervensi palsu 2022 / 2023)
        for py in (2022, 2023):
            r = quick_did(df[df.tahun <= 2023], outcome, "placebo", f"placebo waktu: intervensi palsu {py}",
                          a.B, rng, a.weights, post_year=py)
            if r:
                rob.append(r)
    rob = [r for r in rob if r]
    for r in rob:
        say(f"    {r['kelompok']:<10} {r['outcome']:<12} {r['spesifikasi'][:58]:<58} beta={r['beta']:>8.4f} "
            f"({r['efek_persen']:+.0f}%) p_t={r['p_t_G1']:.4f} WCB={r['p_wild_bootstrap']:.4f}")
    pd.DataFrame(rows + rob).to_csv(os.path.join(out, "tabel_tambahan_did_inferensi.csv"), index=False)
    say("    Baca placebo seleksi: bila 10 kontrol 'ekstrem' juga menunjukkan lonjakan besar, "
        "sebagian hasil utama adalah regresi ke rata-rata; bila ~0, hasil utama tidak dijelaskan oleh seleksi.")

    # ---- [8] Cek reproduksi terhadap statsmodels (pipeline) ------------------------------
    if not a.skip_statsmodels:
        try:
            import statsmodels.formula.api as smf
            d = df.copy()
            m = smf.ols("ln_download ~ treat_post + C(tahun) + C(kode_bps)", data=d).fit(
                cov_type="cluster", cov_kwds={"groups": d["prov_name"]})
            Xt, yt = tw.partial(model_cols(d, "M1")), tw.partial(d["ln_download"].values)
            b, V = tw.crv(Xt, yt)
            say("\n[8] Reproduksi statsmodels vs mesin ini (M1 unduh): "
                f"beta {m.params['treat_post']:.4f} vs {b[0]:.4f};  se {m.bse['treat_post']:.4f} vs {np.sqrt(V[0, 0]):.4f}")
            d["tx21"] = d.is_treat * (d.tahun == 2021)
            d["tx22"] = d.is_treat * (d.tahun == 2022)
            d["tx24"] = d.is_treat * (d.tahun == 2024)
            d["tx25"] = d.is_treat * (d.tahun == 2025)
            me = smf.ols("ln_download ~ tx21 + tx22 + tx24 + tx25 + C(tahun) + C(kode_bps)", data=d).fit(
                cov_type="cluster", cov_kwds={"groups": d["prov_name"]})
            ft = me.f_test("tx21 = 0, tx22 = 0")
            say(f"    f_test pra-tren statsmodels (cara pipeline): F={float(ft.fvalue):.3f}  "
                f"(bandingkan dgn Wald/q di atas; selisih besar = artefak numerik)")
        except Exception as e:  # noqa
            say(f"\n[8] Cek statsmodels dilewati: {e}")

    # ---- ringkasan ------------------------------------------------------------------------
    with open(os.path.join(out, "ringkasan_analisis_tambahan.md"), "w", encoding="utf-8") as f:
        f.write("# Ringkasan analisis tambahan DiD LEO\n\n```\n" + "\n".join(LOG) + "\n```\n")
    say("\nSelesai. Berkas tabel_tambahan_*.csv dan ringkasan_analisis_tambahan.md ada di: " + out)


if __name__ == "__main__":
    main()