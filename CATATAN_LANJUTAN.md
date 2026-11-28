# Catatan lanjutan: Prototype Pemeriksa URL Phishing

Terakhir diperbarui: 28-11-2026. Baca ini dulu sebelum melanjutkan.

## Posisi sekarang

- **Aplikasi online:** https://phishingchecker-tau.vercel.app (Vercel, proyek `phishingchecker`, tim Hobby `bookpos`).
- **Repo:** https://github.com/DionysiaTristyaning/cekurlphishing (branch `main`). Setiap push ke `main` otomatis deploy ulang. Push dilakukan pemilik proyek sendiri; Claude hanya memandu, tanpa baris co-author.
- Aplikasi ada di `phishing-checker/`: HTML/CSS/JS (`public/`) + fungsi Python (`api/`, `src/`).
- Model: **XGBoost skenario B** dari notebook final `Fix_Deteksi_URL_Phishing_SkenarioB.ipynb` (Bab 5 Cell 16). `features.py` disalin apa adanya dari Bab 3 Cell 8.
- Notebook di Colab (untuk dosen): https://colab.research.google.com/drive/1EhN8J1War2Kvc0WxNORJ5Xt9D1rPokjs (Share → Anyone with the link → Viewer).
- Notebook final dicek 28-11-2026: 70 sel kode semua punya output, tidak ada error, tidak ada kata Streamlit, `features.py` identik, output Bab 4 Cell 11, Bab 4 Cell 18, dan Bab 5 Cell 3 sama persis dengan versi sebelumnya (model sama), Bab 5 Cell 17 ada beserta angkanya.
- **72 tes lulus dengan model asli**, termasuk parity (skor aplikasi = notebook, toleransi 1e-6).
- Situs online diuji dengan 33 baris `golden_cases.csv`: 31 keputusan sama dengan notebook, 0 berbeda, 2 masukan ekstrem sengaja ditolak validasi.
- Screenshot model asli ada di `pratinjau_ui/` (7 gambar, dibuat 27-11 sebelum alasan kode negara dihapus; gambar `3_hijau.png` masih memuat kalimat itu).
- Menjalankan lokal: `cd phishing-checker` lalu `.venv-colab\Scripts\python.exe dev_server.py`, buka http://localhost:8000. Tes: `.venv-colab\Scripts\python.exe -m pytest`.

## Hasil notebook (SkenarioB)

- Model terbaik: **XGBoost** (seri dengan Random Forest, dipilih karena selisih latih-val lebih kecil lalu AUC lebih tinggi).
- Data uji (ambang 0,5): akurasi 0,8251 | presisi 0,9236 | recall 0,6421 | F1 0,7575 | Macro F1 0,8104 | ROC-AUC 0,8578. Target 2 dari 5 tercapai (presisi, ROC-AUC).
- Arah label: notebook membalik label (Bab 3 Cell 9: **phishing = 1**), skor = `predict_proba[:, 1]`.
- Versi Colab: Python 3.13, scikit-learn 1.6.1, xgboost 3.4.1, pandas 2.2.3, numpy 2.4.6, joblib 1.6.0.
- Bukti untuk laporan: notebook Bab 4 Cell 11 memberi skor 0,424 untuk "bukan url" dan 0,991 untuk teks kosong. Karena itu aplikasi menolak input seperti ini sebelum sampai ke model.

### Notebook Eksplor (`Deteksi_URL_Phising_Eksplor.ipynb`)
- Berisi skenario A (21 fitur bawaan dataset, split acak, F1 uji 0,9973) dan skenario B. **Skenario B identik** dengan notebook SkenarioB: 15 fitur host sama, split sama, parameter tuning sama, hasil uji sama persis.
- Skenario A tidak bisa dipakai aplikasi: 4 dari 21 fitur tidak bisa dihitung dari URL baru (butuh tabel acuan pembuat dataset), dan 100% URL legitimate berawalan `https://www.` (jalan pintas).
- Beda: Eksplor **tidak punya sel ekspor model**, `features.py`-nya berisi 17 fitur tambahan (nilai 15 fitur host identik), dan **target keberhasilan 0,90/0,95** (1 dari 5 tercapai) vs SkenarioB 0,85 (2 dari 5).

## Keputusan yang sudah diambil

| Topik | Keputusan |
|---|---|
| Platform | **Vercel** (28-11). Bab 1 dan Bab 6 laporan perlu diubah dari "berbasis Streamlit" |
| Tampilan | Satu halaman: judul → Tujuan & Manfaat (dari Bab 1) → input → hasil → contoh perbandingan BRI → Cara kerja & batasan |
| Hasil | Hanya **merah** "Terindikasi phishing" / **hijau** "Tidak terindikasi phishing". **Tanpa angka skor**, tanpa bilah skor |
| Label hijau | "Tidak terindikasi phishing", bukan "aman" atau "valid" (aturan keras no. 6 system design) |
| Alasan | Kalimat "Berdasarkan alamat `host`, tautan ini terindikasi phishing karena: …", berlabel "Penjelasan perkiraan". Kalimat pemicu dari system design bagian 6 |
| Alasan kode negara (28-11) | Pemicu `tld_is_cc` **dihapus**. Crosstab data latih di Colab: phishing 42,4% (kode negara) vs 42,9% (lainnya). Model tidak berubah; notebook tidak perlu diubah |
| Ambang | Dari `bundle["threshold"]` (0,5), disebut di bagian Cara kerja |
| Contoh URL | Teks saja, tidak bisa diklik: resmi `https://ib.bri.co.id/` vs. phishing ilustrasi `http://bri.co.id-login.verifikasi-akun.xyz/ib/` |
| CSV / banyak URL | Dihapus |
| Bukan URL (27-11) | Ditolak bila host kurang dari 2 bagian bertitik (kecuali IP) atau mengandung spasi. Contoh: "halo dunia", "abc", "12345". Hanya validasi input |
| Alamat IP (27-11) | **Tidak ditolak**, tetap dinilai model. Batasan IPv4 saja dan cek bentuk saja ditulis di Keterbatasan |
| Keterbatasan (27-11) | Mengikuti notebook. Kalimat spec "hasil per domain jauh lebih rendah daripada split acak" dihapus karena notebook Bab 4 Cell 18 mencatat selisihnya hanya ~0,006 F1 |
| Arti 15 fitur (27-11) | Sama persis dengan `arti_fitur` notebook Bab 3 Cell 17 |
| xgboost-cpu (28-11) | `xgboost` biasa di Linux ikut memasang library NVIDIA 205 MB → 533 MB, melebihi batas Vercel 500 MB. `xgboost-cpu` 3.4.1 → ±267 MB. Tes parity tetap lulus |
| Pemilihan model (28-11) | **Tetap XGBoost (pilihan A).** Yang diperbaiki teks Bab 1.4 laporan, bukan modelnya. Memilih model dari data uji = kebocoran. RF vs XGBoost: selisih recall 0,0006 (CV) dan 0,0028 (uji), tidak beda nyata (bootstrap per domain F1 −0,0016 s.d. +0,0026); gap latih-val XGBoost lebih kecil (0,0217 vs 0,0339). Teks pengganti Bab 1.4 ada di bagian "Untuk laporan" |
| Keterbatasan recall (28-11) | Butir keterbatasan kini dihitung dari `model_info.json`: "Pada data uji, sekitar 36% URL phishing lolos tanpa peringatan (recall 0,6421)…" |
| Nama dataset (28-11) | Halaman memakai "PhiUSIIL Phishing URL (Website) Dataset (Kaggle)", sama dengan notebook |
| Repo Public (28-11) | Tetap **Public** agar dosen bisa membuka, kecuali dosen meminta private |
| `"memory"` di vercel.json (28-11) | Dihapus; Vercel memakai bawaannya |
| Lingkungan lokal (28-11) | `.venv` lama (streamlit, playwright, 715 MB) dihapus. Pakai `.venv-colab` (Python 3.13, versi Colab, xgboost-cpu) |
| Model di Windows | Model dari Colab tidak bisa dimuat langsung di Windows (format `rng_state`). `dev_windows.py` menyesuaikan hanya di Windows untuk tes/server lokal; tidak ikut deploy |

## Contoh kasus untuk laporan Bab 6

| URL | Hasil | Jenis | Penyebab |
|---|---|---|---|
| `https://flearn.uksw.edu/login/index.php` | Merah (skor 0,597) | False positive | Subdomain selain `www`; data latih legitimate 100% berawalan `https://www.` |
| `https://account.adobe.com` | Merah (0,762) | False positive | Subdomain + kata "account" di daftar kata mencurigakan |
| `https://k1ikbca.com` | Hijau (0,354) | False negative | Typosquatting (l → 1); model tidak mengenal nama merek, fiturnya hampir sama dengan `klikbca.com` (0,218) |
| `http://bri.co.id-login.verifikasi-akun.xyz/ib/` | Merah | Benar | Kata mencurigakan, banyak subdomain, banyak tanda hubung |

## Dukungan data untuk kalimat alasan (data latih, rata-rata phishing 42,7%)

Dihitung di notebook, Bab 5 Cell 17, pada data latih (28-11-2026). Tangkapan layar disimpan pemilik proyek untuk laporan Bab 6.3. Sel ini ada di notebook final `Fix_Deteksi_URL_Phishing_SkenarioB.ipynb`.

| Kalimat alasan | n | % phishing |
|---|---|---|
| `free_host = 1` | 21.668 | 100% |
| `is_ip = 1` | 497 | 100% |
| `has_punycode = 1` | 128 | 100% |
| `kw_in_host ≥ 1` | 5.371 | 83,1% |
| `num_subdomains ≥ 2` | 12.493 | 88,7% |
| `host_digits ≥ 4` | 16.412 | 98,3% |
| `host_hyphens ≥ 2` | 12.166 | 93,4% |
| `tld_is_cc = 1` (alasan dihapus) | 55.295 | 42,4% |
| TLD lain | 19.150 | 90,9% |
| Rata-rata data latih | | 42,7% |

Catatan Bab 5.5: `free_host` 100% phishing berarti dataset tidak berisi situs sah di blogspot, github.io, dan sejenisnya. Di dunia nyata situs sah ada di sana, jadi model akan menandainya merah. Itu bias dataset.

## Untuk laporan

- **Teks pengganti "Pemilihan model" di Bab 1.4:** "Pemilihan model dilakukan pada data latih dengan validasi silang 5 lipatan per domain (GroupKFold), berdasarkan F1-score kelas phishing. Bila dua model berselisih kurang dari 0,005, dipilih yang selisih skor latih–validasinya paling kecil, lalu ROC-AUC tertinggi. Data uji dipakai satu kali untuk evaluasi akhir model terpilih. Batas seri dan aturan pemecah seri ditetapkan setelah melihat hasil validasi."
- Recall tetap target keberhasilan, bukan kunci pemilihan. Hasil: 2 dari 5 target model tercapai (presisi, ROC-AUC); target prototype tercapai.
- Bab 1 dan Bab 6 laporan sudah menulis Vercel. Bab 1 notebook final juga sudah tidak menulis Streamlit.
- Notebook yang dipegang dosen masih versi lama (tanpa Bab 5 Cell 17, Bab 1 masih Streamlit). Bila memungkinkan, kirim link Colab atau versi final ke dosen.
- Samakan nama dataset di sampul dan 2.1 laporan ("Phishing URL - Websites Dataset") dengan notebook: "PhiUSIIL Phishing URL (Website) Dataset".
- URL BRI resmi sudah dicek: pemberitaan yang mengutip BRI menyebut https://ib.bri.co.id.

## Masih ditunggu

1. Ambil screenshot baru dari situs online setelah perubahan 28-11 ter-deploy (`pratinjau_ui/` sudah usang; `3_hijau.png` masih memuat alasan kode negara).
2. Undangan collaborator ke akun `kenan-bot` masih menunggu diterima. Pastikan akun itu memang milik teman yang dimaksud.
