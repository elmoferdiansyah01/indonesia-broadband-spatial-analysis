# Ringkasan analisis tambahan DiD LEO

```
======================================================================================
ANALISIS TAMBAHAN DiD LEO  (B = 9999, permutasi = 5000, bobot = webb)
======================================================================================

[0] Rekonstruksi panel: N=2939, kab/kota=507, perlakuan=10, kontrol=497, provinsi=38
    OK: identik dengan log pipeline (2939 / 507 / 10 / 497).

[1] Daerah perlakuan (10) :
    9109  TAMBRAUW                     PAPUA BARAT DAYA       tahun valid: 2022,2024,2025  unduh 4.63->49.88  latensi 579.0->95.63
    9112  PEGUNUNGAN ARFAK             PAPUA BARAT            tahun valid: 2022,2023,2024,2025  unduh 5.79->28.17  latensi 604.51->249.93
    9402  JAYAWIJAYA                   PAPUA PEGUNUNGAN       tahun valid: 2021,2022,2023,2024,2025  unduh 10.86->34.4  latensi 198.13->146.45
    9411  PUNCAK JAYA                  PAPUA TENGAH           tahun valid: 2022,2023,2024,2025  unduh 3.06->46.9  latensi 739.5->178.17
    9416  YAHUKIMO                     PAPUA PEGUNUNGAN       tahun valid: 2022,2023,2024,2025  unduh 18.74->43.87  latensi 518.54->137.72
    9417  PEGUNUNGAN BINTANG           PAPUA PEGUNUNGAN       tahun valid: 2022,2023,2024,2025  unduh 4.38->75.23  latensi 776.84->143.74
    9418  TOLIKARA                     PAPUA PEGUNUNGAN       tahun valid: 2022,2023,2024,2025  unduh 4.2->46.95  latensi 778.17->135.64
    9435  INTAN JAYA                   PAPUA TENGAH           tahun valid: 2022,2023,2024,2025  unduh 13.9->65.62  latensi 650.36->89.33
    9433  PUNCAK                       PAPUA TENGAH           tahun valid: 2022,2023,2024,2025  unduh 7.5->79.59  latensi 453.73->119.68
    9434  DOGIYAI                      PAPUA TENGAH           tahun valid: 2022,2024,2025  unduh 6.16->59.28  latensi 63.53->79.89
    Provinsi berisi perlakuan: 4 dari 38 -> PAPUA TENGAH(4), PAPUA PEGUNUNGAN(4), PAPUA BARAT DAYA(1), PAPUA BARAT(1)
    !! Perlakuan terkonsentrasi di <=5 klaster. Wild cluster bootstrap bisa tidak andal (MacKinnon & Webb 2017); utamakan randomization inference & uji placebo.

[6] Daerah di data tetapi tidak masuk panel DiD: 6
    9430  LANNY JAYA                   PAPUA PEGUNUNGAN       tidak ada tahun 2020-2023 yang valid -> klaster pra-intervensi tidak dapat dibentuk
    9428  MAMBERAMO RAYA               PAPUA                  tidak ada tahun 2020-2023 yang valid -> klaster pra-intervensi tidak dapat dibentuk
    9431  MAMBERAMO TENGAH             PAPUA PEGUNUNGAN       tidak ada tahun 2020-2023 yang valid -> klaster pra-intervensi tidak dapat dibentuk
    9432  YALIMO                       PAPUA PEGUNUNGAN       tidak ada tahun 2020-2023 yang valid -> klaster pra-intervensi tidak dapat dibentuk
    7414  BUTON TENGAH                 SULAWESI TENGGARA      tidak ada tahun 2020-2023 yang valid -> klaster pra-intervensi tidak dapat dibentuk
    7413  MUNA BARAT                   SULAWESI TENGGARA      tidak ada tahun 2020-2023 yang valid -> klaster pra-intervensi tidak dapat dibentuk
    Panel tidak seimbang: 2939 observasi dari maks 3042 (103 kab/kota-tahun hilang karena tes < 30).
    Perlakuan tanpa tahun 2020 valid: 10 dari 10.

[7] Median pra -> pasca (basis sama dengan DiD, median atas observasi unit-tahun):
    Perlakuan  unduh 6.16->50.42 (+718.4%)   latensi 645.83->119.31 (-81.5%)
    Kontrol    unduh 19.12->36.58 (+91.3%)   latensi 20.67->24.13 (+16.8%)

[3] DiD utama dengan inferensi alternatif (klaster = provinsi, G = 38)
    Pool RI 'semua' = 507 unit; pool 'data tipis' (rata-rata tes pra-2024/tahun <= 968) = 94 unit
    ln_download  1. TWFE baseline     beta=  1.5486 se=0.1130 (+370%)  p: normal=0.0000 t=0.0000 WCB=0.0233 RI=0.0002 RI-tipis=0.0002
    ln_download  2. TWFE + tren grup  beta=  1.3996 se=0.6323 (+305%)  p: normal=0.0269 t=0.0331 WCB=0.1360 RI=0.0002 RI-tipis=0.0006
    ln_download  3. TWFE + ln_tests   beta=  1.4955 se=0.1246 (+346%)  p: normal=0.0000 t=0.0000 WCB=0.0228 RI=0.0002 RI-tipis=0.0002
    ln_latency   1. TWFE baseline     beta= -1.3525 se=0.0810 (-74%)  p: normal=0.0000 t=0.0000 WCB=0.0118 RI=0.0002 RI-tipis=0.0002
    ln_latency   2. TWFE + tren grup  beta= -1.1602 se=0.3194 (-69%)  p: normal=0.0003 t=0.0008 WCB=0.2703 RI=0.0002 RI-tipis=0.0002
    ln_latency   3. TWFE + ln_tests   beta= -1.4989 se=0.1091 (-78%)  p: normal=0.0000 t=0.0000 WCB=0.0084 RI=0.0002 RI-tipis=0.0002

[4] Event-study (basis 2023) dan uji pra-tren
    ln_download  2021  beta= -0.8697 se=0.3236 p_t=0.0107 WCB=0.6642
    ln_download  2022  beta=  0.0170 se=0.4801 p_t=0.9720 WCB=0.9696
    ln_download  2024  beta=  1.5392 se=0.4037 p_t=0.0005 WCB=0.1074
    ln_download  2025  beta=  1.5023 se=0.4109 p_t=0.0008 WCB=0.1108
    ln_download  gabungan pra-tren: Wald=1725.302  F=862.651  p(F)=0.0000  p(WCB)=0.3263  cond(V)=1.1e+03  korelasi antar-koefisien=0.998
      !! Koefisien pra-tren sangat berkorelasi / kovarians hampir singular: statistik F gabungan tidak dapat dipercaya. JANGAN laporkan F ini.
      !! p(F) signifikan tetapi p(WCB) tidak: uji gabungan berbasis kovarians klaster terlalu optimistis dengan sedikit klaster perlakuan. Laporkan koefisien per tahun + p(WCB).
    ln_latency   2021  beta= -0.0941 se=0.1396 p_t=0.5047 WCB=0.5939
    ln_latency   2022  beta= -0.2062 se=0.2219 p_t=0.3587 WCB=0.6819
    ln_latency   2024  beta= -1.2834 se=0.2172 p_t=0.0000 WCB=0.0768
    ln_latency   2025  beta= -1.6553 se=0.1443 p_t=0.0000 WCB=0.0368
    ln_latency   gabungan pra-tren: Wald=1.043  F=0.522  p(F)=0.5979  p(WCB)=0.8233  cond(V)=2.7e+01  korelasi antar-koefisien=0.912
      !! Koefisien pra-tren sangat berkorelasi / kovarians hampir singular: statistik F gabungan tidak dapat dipercaya. JANGAN laporkan F ini.

[5] Uji seleksi dan robustness desain (spesifikasi baseline M1)
    robustness ln_download  tanpa tahun 2021                                           beta=  1.5111 (+353%) p_t=0.0000 WCB=0.0336
    robustness ln_download  panel seimbang 2021-2025                                   beta=  0.7750 (+117%) p_t=0.0000 WCB=0.1952
    robustness ln_download  kontrol terpadan (n=14; jarak Euclid terstandar rata-rata  beta=  0.9871 (+168%) p_t=0.0000 WCB=0.0001
    placebo    ln_download  placebo seleksi: 10 kontrol latensi pra tertinggi          beta=  0.6492 (+91%) p_t=0.0000 WCB=0.0038
    placebo    ln_download  placebo seleksi: 10 kontrol unduh pra terendah             beta=  0.2204 (+25%) p_t=0.0976 WCB=0.0297
    placebo    ln_download  placebo waktu: intervensi palsu 2022                       beta=  1.4963 (+346%) p_t=0.0000 WCB=0.2138
    placebo    ln_download  placebo waktu: intervensi palsu 2023                       beta=  0.0766 (+8%) p_t=0.8972 WCB=0.8059
    robustness ln_latency   tanpa tahun 2021                                           beta= -1.3518 (-74%) p_t=0.0000 WCB=0.0120
    robustness ln_latency   panel seimbang 2021-2025                                   beta= -0.3047 (-26%) p_t=0.0000 WCB=0.2337
    robustness ln_latency   kontrol terpadan (n=14; jarak Euclid terstandar rata-rata  beta= -1.0231 (-64%) p_t=0.0000 WCB=0.0053
    placebo    ln_latency   placebo seleksi: 10 kontrol latensi pra tertinggi          beta= -0.6495 (-48%) p_t=0.0000 WCB=0.0017
    placebo    ln_latency   placebo seleksi: 10 kontrol unduh pra terendah             beta= -0.2828 (-25%) p_t=0.0644 WCB=0.1886
    placebo    ln_latency   placebo waktu: intervensi palsu 2022                       beta= -0.6478 (-48%) p_t=0.0000 WCB=0.2169
    placebo    ln_latency   placebo waktu: intervensi palsu 2023                       beta=  0.0968 (+10%) p_t=0.5571 WCB=0.7882
    Baca placebo seleksi: bila 10 kontrol 'ekstrem' juga menunjukkan lonjakan besar, sebagian hasil utama adalah regresi ke rata-rata; bila ~0, hasil utama tidak dijelaskan oleh seleksi.

[8] Reproduksi statsmodels vs mesin ini (M1 unduh): beta 1.5486 vs 1.5486;  se 0.1130 vs 0.1130
    f_test pra-tren statsmodels (cara pipeline): F=862.651  (bandingkan dgn Wald/q di atas; selisih besar = artefak numerik)
```
