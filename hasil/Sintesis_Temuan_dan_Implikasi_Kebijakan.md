# SINTESIS EMPIRIS DAN IMPLIKASI KEBIJAKAN

## Berdasarkan Evaluasi Empiris Pipeline Riset 513 Kabupaten/Kota (2020-2025)

---

### 1. EVALUASI ASUMSI DAN SELEKSI MODEL EKONOMETRIKA SPASIAL

1. **Transformasi Logaritmik Natural & Normalitas Galat:**

   - Transformasi logaritmik natural pada variabel kualitas broadband menstabilkan varians galat. Uji Jarque-Bera pada spesifikasi logaritmik menghasilkan nilai statistik 0.96 (p = 0,6195), yang tidak menolak hipotesis nol normalitas galat (*tabel_4_komparasi_ekonometrika_spasial.csv*).

2. **Kaidah Anselin & Kebaikan Model Spasial:**

   - Baterai diagnostik Lagrange Multiplier mengonfirmasi dependensi spasial yang signifikan (LM Error = 437.35, p <0,001; LM Lag = 273.55, p <0,001) (*tabel_diagnostik_spasial_ols.csv*).

   - Pada model QoS baseline, **Spatial Durbin Model (SDM)** terpilih sebagai spesifikasi optimal dengan AIC terendah sebesar **-616.53** (BIC = **-582.61**), mengungguli SEM (AIC = -593.95) dan koefisien autoregresif spasial $\rho = 0.7065$ (p < 0,001). Uji Likelihood Ratio menolak restriksi SEM ($LR = 28.58, p <0,001$) dan restriksi SLM ($LR = 143.81, p <0,001$).

   - Dekomposisi dampak spasial LeSage & Pace (2009) mengungkap bahwa dampak tidak langsung (limpahan) kapasitas unggah bernilai **-0.0542** dan tidak signifikan secara statistik (95% CI: [[-0.2653; 0.1489]]) (*tabel_dampak_spasial_sdm.csv*). Sebaliknya, dampak tidak langsung `ln_tests` negatif (-0.0414; CI [[-0.0750; -0.0056]]), dengan dampak langsung juga negatif (-0.055). Temuan ini tidak menemukan bukti empiris limpahan fisik kapasitas unggah antarkabupaten (95% CI mencakup nol pada seluruh spesifikasi W). Meskipun koefisien lag spasial mentah kapasitas unggah bernilai negatif signifikan ($\theta_{\text{upload}} = -0.5022, p < 0,001$ pada SDM Baseline dan $-0.3817, p < 0,001$ pada Geo 2 Restricted SDM), tidak signifikannya dampak tidak langsung kumulatif dijelaskan secara matematis oleh fenomena saling membatalkan (*canceling-out effect*). Dalam dekomposisi LeSage–Pace, aproksimasi dampak tidak langsung orde pertama dinyatakan sebagai $\text{Indirect} \approx \rho \beta_{\text{upload}} + \theta_{\text{upload}}$. Dengan umpan balik autoregresif spasial positif $\rho \beta \approx 0.7065 \times 0.6850 = +0.4839$ dan koefisien lag spasial negatif $\theta \approx -0.5022$, kedua komponen tersebut saling menetralkan secara proporsional sehingga dampak marjinal bersih limpahan antarwilayah berada di sekitar nol (-0.0542; p > 0.05).

   - Evaluasi galat spasial pada Spatial Error Model (SEM) menunjukkan bahwa galat mentah ($u = y - X\beta$) memiliki Moran's I sebesar 0.6736 (p 0,0010). Ketika galat terfilter inovasi murni ($e = (I - \lambda W)u = u - \lambda W u$) diuji, nilai Moran's I tercatat I = -0.0439 (p = 0,0500), berada di ambang batas signifikansi 5% (marginal); konsisten dengan Moran residual Restricted SDM (I = -0.0280; p = 0,1650) dan SDM Baseline (I = -0.0347; p = 0,0960). Residu SDM memperlihatkan dependensi spasial sisa yang marginal pada taraf signifikansi 10% (p < 0,10), namun tidak signifikan pada taraf 5%.

3. **Uji Ketahanan Spesifikasi Latensi:**

   - Koefisien latensi pada baseline OLS bernilai positif semu (+0.1161, p <0,001). Ketika diuji ketahanannya, inklusi dummy Latensi Tinggi membuat koefisien latensi menjadi netral (-0.0167, p = 0,4573), dan pada sub-sampel tanpa klaster Latensi Tinggi (N=464), koefisien berbalik menjadi negatif signifikan (-0.0839, p = 0,0014 pada OLS; -0.0715, p <0,001 pada SEM) (*tabel_uji_spesifikasi_latensi.csv*). Penambahan suku kuadratik $\ln(\text{latency})^2$ mengonfirmasi kurva U cembung ($\beta_1 = -0.5375, \beta_2 = +0.0821, p < 0,001$) dengan titik balik minimum pada $\approx 26,4\text{ ms}$. Di bawah 26,4 ms, latensi berkorelasi negatif dengan kecepatan unduh sesuai dinamika transmisi fisik terestrial (FTTH/4G); sedangkan di atas 26,4 ms, pembalikan arah bukan pelanggaran transmisi TCP, melainkan mencerminkan kurva komposisi teknologi (*technological composition curve*), yaitu masuknya teknologi non-terestrial berkapasitas besar (satelit LEO/microwave backhaul jarak jauh) di kawasan pedalaman/3T yang menyajikan throughput unduh tinggi di tengah latensi propagasi yang lebih panjang.

---

### 2. AUDIT INTEGRITAS DATA, SPATIAL JOIN, & DEMARKASI PERBATASAN

1. **Audit Parquet 24 Kuartal (2020-2025):**

   - Dataset mentah Ookla Speedtest mencakup **122,149,502 tes** (122.15 juta tes) pada **1,628,715 tile-kuartal** (*tabel_audit_kuartal_mentah.csv*).

   - Dari total tes mentah, sebanyak 84.66 juta tes (69.31%) dipetakan ke dalam 513 wilayah kab/kota NKRI. Sebanyak 37.49 juta tes (30.69%) berada di luar batas daratan kabupaten/kota Indonesia.

   - Nilai kecepatan unduh maksimum nasional tercatat di Kabupaten Boven Digoel, Papua Selatan (72,47 Mbps; latensi rata-rata 134,08 ms; 740 tes) yang merefleksikan fenomena dispersi sampel kecil ke atas (*small-sample upward dispersion*) pada terminal satelit terpusat di pusat pemerintahan. Potensi bias skala uji sukarela ini dimitigasi secara konsisten dalam seluruh spesifikasi ekonometrika spasial dengan menyertakan kontrol $\ln(\text{tests})$ ($\beta \approx -0,055; p < 0,001$).

2. **Dekomposisi Asal Tile Terbuang & Anomali Batas Maritim:**

   - Audit geodesik menunjukkan bahwa **99.57% dari 37.49 juta tes yang berada di luar daratan berasal dari wilayah yurisdiksi negara tetangga**, didominasi oleh Semenanjung Malaysia (68.84%), Singapura (23.11%), Sabah/Sarawak (6.09%), Brunei Darussalam (1.44%), dan Timor Leste (0.09%) (*tabel_audit_tes_per_negara.csv*). Wilayah perairan laut terluar Indonesia hanya menyumbang 0.43% (162,747 tes).

   - Proporsi retensi tes tahun 2020 (42.35%) berkaitan dengan tingginya penetrasi uji coba Ookla di kawasan perkotaan padat Malaysia dan Singapura di dalam bounding box data mentah. Di wilayah Indonesia sendiri, sebanyak 2,777,947 tes (2.78 juta tes) dipertahankan secara utuh pada tahun 2020.

3. **Sensitivitas Radius Fallback Pesisir (10, 25, 50 km) dengan Masking Asing:**

   - Uji sensitivitas dinamis dengan polygon masking negara tetangga dan aturan demarkasi batas maritim menunjukkan bahwa kecepatan unduh Kota Batam stabil pada **29.74 Mbps** (681,387 tes) pada radius 10 km, 25 km, maupun 50 km (*tabel_sensitivitas_pesisir_dengan_mask_asing.csv*). Sebaliknya, tanpa masking negara asing, kecepatan unduh Batam melonjak drastis pada radius 25 km (92.38 Mbps) dan 50 km (129.99 Mbps) akibat serapan sinyal BTS Singapura.

   - Stabilitas klaster K-Means terjaga dengan nilai Adjusted Rand Index (ARI) sebesar **0.98** pada radius 25 km dan **0.98** pada radius 50 km relatif terhadap basis 10 km. Ambang fallback 10 km dengan mask asing diadopsi sebagai spesifikasi utama yang paling andal secara metodologis.

   - Audit tile perbatasan darat mencatat bahwa aturan demarkasi maritim terfokus secara presisi pada zona perbatasan internasional Selat Singapura (Kota Batam dan Bintan) serta perbatasan darat/laut Sabah di Pulau Sebatik (Nunukan), mengeliminasi kebocoran sinyal BTS daratan asing tanpa membuang tile kepulauan terluar Indonesia (*tabel_audit_tile_asing_dalam_fallback_10km.csv*).

---

### 3. DINAMIKA TEKNOLOGI KLASTER & PENGUJIAN LEO / STARLINK

1. **Karakteristik Klaster K-Means (K=3):**

   - Evaluasi klaster K-Means membandingkan K=2 hingga K=8 menunjukkan bahwa partisi K=3 mendominasi secara simultan pada tiga kriteria validasi: koefisien Silhouette tertinggi (0.4296 vs 0.3856 pada K=2 dan 0.3191 pada K=4), indeks Calinski-Harabasz puncak (324.17), dan indeks Davies-Bouldin terendah/terbaik (0.9052), dengan stabilitas bootstrap ARI sebesar 0.9742 (*tabel_evaluasi_klaster.csv*).

   - Tipologi membagi 513 wilayah ke dalam 3 kelompok: **Latensi Tinggi (N=49)**, **Standar (N=340)**, dan **Unggah Tinggi - Latensi Rendah (N=124)** (*tabel_2_profil_klaster.csv*).

   - Analisis rasio tes per perangkat menghasilkan nilai median yang seimbang (25.29 pada Latensi Tinggi vs 25.83 pada Standar), mengonfirmasi bahwa klaster Latensi Tinggi bukan merupakan artefak pengukuran dari segelintir perangkat (*tabel_sebaran_rasio_tes_perangkat.csv*).

   - Rerata latensi pada klaster Latensi Tinggi tercatat sebesar 132.42 ms (*tabel_2_profil_klaster.csv*). Tepat 3 kabupaten memiliki latensi rata-rata multi-tahun di atas 450 ms: **PEGUNUNGAN BINTANG (460.29 ms, PAPUA PEGUNUNGAN)**, **PUNCAK JAYA (458.84 ms, PAPUA TENGAH)**, **TOLIKARA (456.90 ms, PAPUA PEGUNUNGAN)** (*tabel_kabkota_latensi_diatas_450ms.csv*). Wilayah-wilayah tersebut berada di kawasan pedalaman Papua.

2. **Uji Difference-in-Differences (DiD) & Event-Study LEO:**

   - Panel data tahunan 2020-2025 diselaraskan dengan ambang batas yang sama persis dengan agregasi cross-section (30 tes per kabupaten-tahun), menghasilkan panel analitis sebanyak **2,939 observasi** pada **507 kabupaten/kota**. Seluruh galat baku diestimasi menggunakan Cluster-Robust Standard Errors (CRV1) pada level **38 provinsi**.

   - Untuk mengeliminasi bias penentuan perlakuan pasca-intervensi (*look-ahead bias*), klaster K-Means dibentuk secara murni dari data pra-intervensi (2020–2023). Kelompok perlakuan (*treat*) diidentifikasi secara objektif dari klaster Latensi Tinggi pra-intervensi (10 kabupaten/kota 3T pedalaman Papua).

   - Kecepatan unduh median pada klaster terperiksa meningkat dari 6.16 Mbps (pra-2024) menjadi 50.42 Mbps (pasca-2024), mencatat pertumbuhan sebesar **+718.4%**, dibandingkan pertumbuhan kelompok kontrol sebesar **+91.3%** (*tabel_uji_did_leo_satelit.csv*).

   - Estimasi DiD Two-Way Fixed Effects dengan Clustered SE per provinsi menghasilkan koefisien:

     - Model 1 (Baseline TWFE): $\beta = +1,5486$ ($p < 0,001$).

     - Model 2 (Pre-Trend Adjusted TWFE / Penyesuaian Pra-Tren): $\beta_{\text{adj}} = +1.3996$ (SE = 0.6323, p = 0,0269) (*tabel_uji_did_leo_satelit.csv*).

     - Model 3 (TWFE Tambahan dengan Kontrol `ln_tests` / Uji Robustness): $\beta = +1,4955$ ($p < 0,001$). Inklusi `ln_tests` diposisikan sebagai variabel pasca-intervensi untuk menguji sensitivitas terhadap aktivitas pengujian.

   - Model Event-Study dengan tahun 2023 sebagai referensi basis mengungkapkan bahwa uji simultan pra-tren (Joint F-test 2021-2022) menghasilkan $F = 862.651$ (p = <0,001), yang menunjukkan adanya perbedaan tren pertumbuhan awal sebelum 2024 (*tabel_event_study_leo.csv*). Oleh karena itu, Model 2 Pre-Trend Adjusted menjadi spesifikasi rujukan yang paling andal secara metodologis.

   - Uji Mekanisme LEO Satelit via DiD Latensi Jaringan: Pemeriksaan langsung terhadap variabel latensi mengonfirmasi penurunan latensi yang dramatis pada kelompok terperiksa pasca-2024 (Model 1 TWFE $\beta = -1.3525, p < 0,001$; Model 2 Pre-Trend Adjusted $\beta_{\text{adj}} = -1.1602, p < 0,001$). Median latensi kelompok terperiksa terpangkas dari 645.83 ms menjadi 119.31 ms (reduksi -81.5%). Uji simultan pra-tren latensi (2021-2022) menghasilkan $F = 0.522$ (p = 0,5979), mengindikasikan bahwa asumsi tren sejajar pada latensi terpenuhi secara bersih sebelum intervensi LEO (*tabel_uji_did_latensi.csv*, *tabel_event_study_latensi.csv*).

   - Waktu peningkatan diskret dan penurunan latensi simultan ini konsisten dengan masuknya layanan konstelasi satelit orbit rendah (LEO) yang memperoleh izin penyelenggaraan telekomunikasi melalui sistem Online Single Submission (OSS) dan mulai beroperasi secara komersial di Indonesia pada Mei 2024. Temuan ini dilaporkan secara berimbang sebagai pola yang konsisten dengan penetrasi teknologi LEO pada wilayah non-terestrial.

---

### 4. MODEL A GEOGRAFIS & EVALUASI BOBOT W

1. **Penguatan Daya Penjelas & Peran Efek Tetap Regional:**

   - Penambahan kovariat jarak geodesik ke Jakarta (IIX), jarak ke Cable Landing Station (CLS) terdekat, status kota, dan efek tetap regional meningkatkan nilai $R^2$ OLS dari 0.5497 menjadi **0.7123** (*tabel_komparasi_model_A_geografis.csv*).

   - Dalam Model A Geografis 2 (Restricted SDM), koefisien jarak ke Jakarta ($\beta = -0.0110, p = 0,2804$) dan jarak ke CLS terdekat ($\beta = -0.0188, p = 0,0630$) tidak signifikan secara statistik setelah memasukkan efek tetap regional (*tabel_koefisien_model_A_geografis_lengkap.csv*). Hal ini mengindikasikan bahwa disparitas akses antardaerah di Indonesia lebih terikat pada kesenjangan makro-wilayah antarpulau daripada jarak kontinu titik-ke-titik.

   - Berdasarkan kriteria AIC, **Geo 2 Restricted SDM** menghasilkan nilai AIC terendah sebesar **-642.21** (mengungguli Geo 2 SEM dengan AIC = -632.40). Berdasarkan kriteria parsimoni BIC, **Model A QoS Baseline SDM** terpilih sebagai model optimal dengan BIC terendah sebesar **-582.61** karena penalti parameter pada spesifikasi geografis (*tabel_komparasi_model_A_geografis.csv*).

   - Seluruh variabel dalam spesifikasi geografis memiliki nilai VIF < 3,5 (*tabel_uji_vif_geografis.csv*).

2. **Evaluasi Matriks Bobot W:**

   - Di seluruh 6 spesifikasi bobot spasial (k=3, 5, 7, 10, Queen, Distance Band), SDM secara konsisten mengungguli SEM dan SLM berdasarkan kriteria AIC dan uji Likelihood Ratio (p < 0,01) (*tabel_robustness_regresi_w_lengkap.csv*).

   - Dampak tidak langsung kapasitas unggah tidak signifikan di seluruh 6 matriks bobot, menegaskan ketahanan temuan ketiadaan limpahan kapasitas fisik antardaerah (*tabel_dampak_spasial_sdm_per_w.csv*).

---

### 5. MODEL B KONTEKS SOSIOEKONOMI MAKRO BPS & DISPARITAS KOTA-KABUPATEN

1. **Estimasi Model B Sosioekonomi Makro (Cluster SE per 38 Provinsi Kanonik):**

   - Model B mengestimasi determinan sosioekonomi makro terhadap kecepatan unduh logaritmik ($\ln(\text{download})$) menggunakan regresi OLS dengan galat baku terklaster pada 38 provinsi kanonik NKRI (CRV1).

   - Seluruh kovariat Model B (`ln_pdrb_pk`, `ln_ipm`, `ln_kepadatan`, `is_kota`, `ln_tests`) memiliki nilai VIF rendah (< 3,5) (*tabel_uji_vif_model_B.csv*).

   - Hubungan PDRB per kapita dengan kecepatan unduh tidak signifikan secara statistik ($\beta = +0.0287, p = 0,5867$). Koefisien IPM tercatat bernilai negatif ($\beta = -0.8260, p = 0,0201$); dalam konteks ekonometrika parsial setelah mengendalikan status kota (`is_kota`), tingkat pengujian (`ln_tests`), dan output ekonomi (`ln_pdrb_pk`), estimasi ini merupakan korelasi parsial bersyarat yang perlu diposisikan secara hati-hati sebagai hipotesis akademik terkait komposisi indikator non-digital IPM di wilayah perdesaan/perkotaan, bukan kesimpulan kausal bahwa IPM menurunkan kualitas broadband (*tabel_koefisien_model_B.csv*).

   - Galat regresi Model B masih memperlihatkan autokorelasi spasial positif yang signifikan (Moran's I = 0.3850, p <0,001), mengindikasikan bahwa galat baku terklaster per provinsi belum sepenuhnya mengeliminasi ketergantungan spasial antarkabupaten bertetangga. Oleh karena itu, Model B diposisikan sebagai konteks makro deskriptif dengan keterbatasan spasial yang diakui secara eksplisit, dan model ekonometrika spasial Model A tetap menjadi rujukan utama (*tabel_model_B_sosioekonomi.csv*). Estimasi Spatial Error Model (SEM) formal pada Model B mengonfirmasi stabilitas estimasi premi perkotaan ($\beta_{\text{is\_kota}} = +0.3139, p < 0,001$), yang setara dengan premi kota sebesar **+36.9%** di tengah dependensi galat spasial $\lambda = 0.5740$ ($p < 0,001$) (*tabel_model_B_sem.csv*). Hal ini memperkuat basis empiris estimasi premi perkotaan makro pada kisaran +35% hingga +42% berbasis estimasi spasial di kode.

2. **Dekomposisi Disparitas Kecepatan Kota-Kabupaten:**

   - Pada Model B sosioekonomi makro tanpa pengendalian fitur kualitas jaringan teknis, wilayah kota otonom menunjukkan disparitas total sebesar **+46.9%** ($\beta = +0.3849, p < 0,001$) (*tabel_koefisien_model_B.csv*).

   - Namun, pada Model A Geografis 2 (Restricted SDM) yang mengendalikan kapasitas unggah, latensi, aktivitas uji, dan efek tetap makro-wilayah, disparitas residual bersyarat menyusut menjadi **+4.6%** ($\beta = +0.0448, p = 0,0069$) (*tabel_koefisien_model_A_geografis_lengkap.csv*).

   - Sebagai pembanding, selisih rata-rata mentah pada sampel deskriptif mencatat kecepatan kota sebesar 31.28 Mbps vs kabupaten 26.21 Mbps (selisih deskriptif **+19.4%**) (*tabel_1_statistik_deskriptif.csv*).

---

### 6. ANALISIS LISA KOMPOSIT KUALITAS BROADBAND

1. **Indeks Komposit PCA-Weighted:**

   - Pembobotan PCA menghasilkan kontribusi terbesar pada kapasitas unggah (0.7315), diikuti latensi (0.5464) dan unduh (0.4079), menjelaskan **55.78% varians total** (*hasil_lisa_komposit_kabkota.csv*).

2. **Pola Spasial Komposit:**

   - Analisis LISA dengan koreksi Benjamini-Hochberg FDR (alpha = 0,05) pada Indeks Kualitas mengidentifikasi **33 Hotspot (High-High)** yang terkonsentrasi di **Jawa (25 wilayah)** dan **Bali & Nusa Tenggara (8 wilayah)** (*tabel_rekap_lisa_komposit_per_pulau.csv*).

   - Teridentifikasi **20 Coldspot (Low-Low)** yang terdistribusi di **Papua (18 wilayah)** dan **Sulawesi Tengah (2 wilayah: Buol dan Toli-Toli)** (*tabel_rekap_lisa_komposit_per_pulau.csv*).

   - Pada wilayah Papua, hanya terdapat **1 wilayah High-Low outlier**, yaitu **Kabupaten Manokwari** ($N=1$) (*hasil_lisa_komposit_kabkota.csv*).

   - Uji sensitivitas saringan pengujian $\ge 500$ menunjukkan bahwa wilayah Supiori (tests=402) dan Mamberamo Raya (tests=365) tersaring, sehingga pada sampel pengujian yang lebih besar jumlah coldspot komposit tercatat sebanyak **18 wilayah**.

---

### 7. IMPLIKASI KEBIJAKAN STRUKTURAL

1. **Penanganan Terfokus Koridor Coldspot Komposit:**

   - Hasil analisis komposit mengidentifikasi konsentrasi coldspot sejati pada 18 kabupaten di wilayah Papua dan 2 kabupaten di Sulawesi Tengah (Buol dan Toli-Toli). Temuan ini memberikan dasar empiris untuk memprioritaskan alokasi program pemerataan infrastruktur telekomunikasi pada koridor-koridor spesifik tersebut daripada penyebaran merata yang tidak terarah (*tabel_rekap_lisa_komposit_per_pulau.csv*).

2. **Dekomposisi Kebijakan Disparitas Kota-Kabupaten (Tiga Estimand):**

   - Perbandingan tiga estimand disparitas kota-kabupaten menghasilkan: (1) selisih rata-rata mentah sampel sebesar +19,4% (kota 31,28 Mbps vs kabupaten 26,21 Mbps); (2) premi kota pada Model B Sosioekonomi sebesar +46,9% (β = +0,3849, p <0,001), yang melampaui selisih mentah akibat efek supresi (suppression effect) dari korelasi parsial negatif IPM; serta (3) premi residual bersyarat Model A Geografis (Geo 2 Restricted SDM) yang terkoreksi menjadi +4,6% (β = +0,0448, p = 0,0069) setelah mengendalikan fitur teknis jaringan dan efek tetap regional. Hal ini menegaskan bahwa disparitas performa riil lebih berasosiasi dengan fitur teknis jaringan (kapasitas unggah simetris, latensi jaringan) dan kesenjangan makro antarpulau daripada semata status administratif perkotaan (*tabel_koefisien_model_A_geografis_lengkap.csv*).

3. **Pemantauan Karakteristik Teknologi Satelit LEO:**

   - Terjadinya peningkatan kecepatan unduh median pada klaster Latensi Tinggi yang disertai perubahan rasio unduh terhadap unggah (dari 1.94 pada 2023 menjadi 3.96 pada 2025) menggarisbawahi perlunya pemantauan berkelanjutan terhadap adopsi teknologi satelit LEO, terutama terkait kapasitas unggah lokal dan integrasi dengan jaringan domestik (*tabel_tren_tahunan_klaster_2020_2025.csv*).

4. **Reformasi Pendanaan USO Berbasis Koridor Spasial Terpadu:**

   - Ketiadaan bukti empiris limpahan fisik kapasitas unggah antarkabupaten (95% CI mencakup nol pada seluruh 6 spesifikasi W) menunjukkan bahwa pembangunan infrastruktur di satu kabupaten tidak otomatis dinikmati oleh kabupaten tetangganya tanpa integrasi jaringan transmisi fisik. Temuan ini menjadi justifikasi penting mengapa skema pembiayaan USO BAKTI tidak boleh lagi dialokasikan secara sporadis pada titik-titik administratif terisolasi (*point-to-point silos*). Justru ketiadaan limpahan alamiah tersebut menuntut transformasi pembiayaan menjadi **Pendanaan Koridor Spasial Terpadu** yang secara terencana mengintegrasikan transmisi *backhaul* dan serat optik fisik antarkabupaten di dalam koridor klaster coldspot komposit (*tabel_dampak_spasial_sdm_per_w.csv*).

