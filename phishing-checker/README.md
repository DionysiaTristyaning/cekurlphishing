# Pemeriksa URL Phishing

Prototype Bab 6 laporan AM552 Data Science of IS. Aplikasi web satu halaman ini menilai **pola teks** alamat URL dengan model dari notebook (skenario B, 15 fitur host, XGBoost). Halaman statis ada di `public/` dan fungsi Python di `api/`, di-deploy ke **Vercel**.

**Aplikasi online:** https://phishingchecker-tau.vercel.app

**Notebook:** `../Fix_Deteksi_URL_Phishing_SkenarioB.ipynb` (versi final, juga di [Colab](https://colab.research.google.com/drive/1EhN8J1War2Kvc0WxNORJ5Xt9D1rPokjs))

Aplikasi tidak pernah membuka, mengunduh, atau mencari URL yang dimasukkan. URL juga tidak disimpan atau dicatat: URL dikirim lewat badan POST (bukan query string), log server dimatikan, dan halaman tidak memakai cookie atau localStorage.

Spesifikasi awal ada di `../systemdesign.md.md`, dengan perubahan di bawah ini.

## Perubahan dari system design (disetujui pemilik proyek)

| System design | Sekarang | Alasan |
|---|---|---|
| Platform Streamlit, deploy ke Streamlit Community Cloud | **HTML/CSS/JS + fungsi Python di Vercel** | Pemilik proyek lebih paham Vercel dan template tidak mewajibkan Streamlit. Bab 1 dan Bab 6 laporan serta Bab 1 notebook sudah menyebut Vercel. |
| 3 tab (Satu URL, Banyak URL, Tentang model) | **Satu halaman**: judul → tujuan & manfaat → input → hasil → contoh perbandingan → cara kerja & batasan | Permintaan pemilik proyek |
| Tingkat Rendah / Sedang / Tinggi (`tier_batas`) | **Dua kelas**: merah "Terindikasi phishing" bila skor ≥ `bundle["threshold"]`, hijau "Tidak terindikasi phishing" bila di bawahnya | Bab 1.3: klasifikasi biner. Ambang tetap dibaca dari model |
| Kartu hasil memuat "Skor risiko 72 / 100" dan bilah skor | **Tanpa angka skor dan tanpa bilah.** Hasil hanya merah atau hijau. API tidak mengirim skor | Permintaan pemilik proyek: angka skor mudah disalahartikan sebagai persentase. Ambang keputusan (0,5) tetap disebut di bagian "Cara kerja" |
| Tab Banyak URL (CSV) | Dihapus | Satu halaman |
| 3 tombol "Coba contoh" yang mengisi input | **Contoh perbandingan teks saja (tidak bisa diklik)**: login resmi BRI vs. URL phishing ilustrasi untuk halaman yang sama | Permintaan pemilik proyek |
| "Hal yang diperhatikan" | **Alasan** berbentuk kalimat: "Berdasarkan alamat `host`, tautan ini terindikasi phishing karena: …" | Permintaan pemilik proyek. Tetap berlabel "Penjelasan perkiraan" |
| (tidak ada) | Bagian **Tujuan & Manfaat** diringkas dari Bab 1 | Permintaan pemilik proyek |
| Pemicu alasan `tld_is_cc == 1`: "Akhiran domain berupa kode negara; pada data latih akhiran seperti ini lebih sering muncul pada URL phishing." | **Dihapus** (28-11-2026). Fitur `tld_is_cc` tetap dipakai model | Dicek di Colab: phishing 42,4% pada akhiran kode negara vs 42,9% pada lainnya. Klaim tidak didukung data notebook |
| Skor phishing = `predict_proba[:, 1]` | Tetap `predict_proba[:, 1]`, **sudah dipastikan dari notebook** | Dataset asli memakai Phishing = 0, tetapi notebook membalik label sebelum melatih (Bab 3 Cell 9: phishing = 1) dan mengekspor skor dengan `[:, 1]` (Bab 5 Cell 16). Bundle boleh menimpa lewat kunci `kelas_phishing` |
| Bukan URL bila `num_labels == 0` dan `is_ip == 0` | Bukan URL bila host **kurang dari 2 bagian bertitik** (kecuali IP) **atau mengandung spasi** | Dengan `features.py` asli, "halo dunia" dan "abc" tetap punya 1 label sehingga akan dinilai model. Disetujui pemilik proyek 27-11-2026. Hanya validasi input, fitur dan model tidak berubah |
| `xgboost` di `requirements.txt` | **`xgboost-cpu`** versi sama (3.4.1) | Di Linux, `xgboost` ikut memasang library NVIDIA 205 MB sehingga total 533 MB melebihi batas Vercel 500 MB. `xgboost-cpu` (tanpa GPU) total ±267 MB. Model tidak memakai GPU; tes parity tetap lulus |

Label hijau sengaja **bukan** "valid" atau "aman", karena skor rendah tidak menjamin tautan aman (aturan keras no. 6).

## Status (28-11-2026)

| Bagian | Status |
|---|---|
| Halaman (`public/`), API (`api/`), logika (`src/`) | Selesai |
| `features.py` | Diambil apa adanya dari notebook Bab 3 Cell 8 (93 baris) |
| `model_phishing.joblib`, `model_info.json`, `golden_cases.csv` | Dari notebook Bab 5 Cell 16 (XGBoost) |
| Versi library | Sama dengan Colab: Python 3.13, scikit-learn 1.6.1, xgboost 3.4.1 (`xgboost-cpu`), pandas 2.2.3, numpy 2.4.6, joblib 1.6.0 |
| Tes | **72 lulus dengan model asli**, termasuk parity (skor aplikasi = notebook, toleransi 1e-6) |
| Deploy Vercel | **Online.** 33 baris `golden_cases.csv` diuji ke situs: 31 keputusan sama dengan notebook, 0 berbeda, 2 masukan ekstrem ("bukan url", teks kosong) sengaja ditolak validasi |
| URL resmi BRI di contoh perbandingan (`https://ib.bri.co.id/`) | Sudah dicek: pemberitaan yang mengutip BRI menyebut https://ib.bri.co.id |

Bila berkas model hilang atau tidak cocok, API menjawab galat 500 dengan pesan yang menyebut masalahnya, dan halaman menampilkannya. Aplikasi tidak menebak.

### Catatan: model XGBoost di Windows
Model dari Colab (Linux) menyimpan `rng_state` (keadaan pengacak saat melatih) dalam format yang tidak terbaca XGBoost di Windows ("input stream corrupted"). Berkasnya tidak rusak. `dev_windows.py` mengganti `rng_state` saat memuat **hanya di Windows**, untuk tes dan `dev_server.py`. Prediksi tidak memakai pengacak, dan tes parity membuktikan skor tetap sama. Berkas ini tidak ikut deploy; Vercel (Linux) memuat model asli secara langsung.

## Memperbarui model (bila notebook dijalankan ulang)

1. Di Colab, jalankan seluruh notebook (**Runtime → Run all**) sampai Bab 5 Cell 16 "Menyimpan Model dan Berkas untuk Prototype". Sel itu membuat dan mengunduh `model_phishing.joblib`, `model_info.json`, `golden_cases.csv`, dan `features.py`.
2. Ganti keempat berkas di folder `phishing-checker/`.
3. Samakan versi di `requirements.txt` dengan isi `"versi"` di `model_info.json` (tetap pakai `xgboost-cpu`).
4. Jalankan tes. `test_parity.py` harus lulus.
5. Push ke GitHub; Vercel deploy ulang otomatis.

## Menjalankan di komputer sendiri

```bash
cd phishing-checker
py -3.13 -m venv .venv-colab      # Python 3.13, sama dengan Colab
.venv-colab\Scripts\activate      # Windows  (macOS/Linux: source .venv-colab/bin/activate)
pip install -r requirements.txt pytest
python dev_server.py              # model asli
python dev_server.py --pratinjau  # model TIRUAN, hanya untuk melihat tampilan
```

Buka http://localhost:8000. `dev_server.py` memakai handler yang sama dengan fungsi Vercel, jadi perilakunya sama.

## Menjalankan tes

```bash
python -m pytest -v
```

Baris kepala pytest menunjukkan sumber uji:
- `Sumber uji: features.py + model_phishing.joblib ASLI`: hasil ini yang dilaporkan di Bab 6.
- `Sumber uji: PENGGANTI TES`: hanya muncul bila berkas model tidak ada. `test_parity.py` dilewati. **Jangan laporkan hasil ini sebagai hasil model.**

| Berkas tes | Isi |
|---|---|
| `test_parity.py` | Skor = `golden_cases.csv` (toleransi 1e-6), urutan fitur = `bundle["features"]` |
| `test_edge_cases.py` | Aturan "bukan alamat" dengan `features.py` asli, input kosong, bukan URL, terlalu panjang, ekstrem (2.000 karakter, 50 subdomain, angka saja, IP, punycode, non-ASCII), tanpa skema, keputusan dari `threshold`, maksimal 4 alasan, alasan kode negara tidak muncul, socket diblokir, tidak ada library jaringan |
| `test_model_io.py` | Tanpa `kelas_phishing` memakai kelas 1 (notebook), kelas yang tidak ada di model dihentikan, urutan fitur berbeda dihentikan, `threshold` tidak valid |
| `test_api.py` | `/api/periksa` dan `/api/info` lewat HTTP: JSON, input salah, badan rusak/terlalu besar, metode salah, path traversal, galat model jadi 500, URL tidak tercetak ke log |
| `test_halaman.py` | Urutan bagian, tidak ada tautan yang bisa diklik, contoh perbandingan ada, JS tanpa `innerHTML`/penyimpanan, kata "aman"/"pasti"/"peluang"/"valid" hanya dalam penyangkalan, disclaimer ada, HTML tanpa atribut inline (CSP), `vercel.json` memuat berkas model |

## Deploy ke Vercel

Pengaturan yang dipakai (sudah online):

1. Repositori GitHub diimpor di https://vercel.com/new.
2. **Root Directory** = `phishing-checker`. **Application Preset** = **Other** (bukan Python). Build and Output Settings dan Environment Variables dibiarkan kosong. Peringatan "Possible configuration mismatch" boleh diabaikan.
3. Vercel memasang `requirements.txt` untuk fungsi `api/*.py` dan menyajikan `public/` sebagai halaman. Setiap push ke `main` otomatis deploy ulang.

Ukuran: library terpasang ±267 MB di Linux dengan `xgboost-cpu` (batas Vercel 500 MB). Jangan kembali ke paket `xgboost` biasa (533 MB, deploy gagal `LAMBDA_SIZE_EXCEEDED`).

Permintaan pertama setelah lama tidak dipakai bisa lambat beberapa detik (cold start: model dimuat ulang).

## Struktur

```
phishing-checker/
  public/index.html       halaman (satu halaman)
  public/style.css        design tokens system design bagian 10
  public/app.js           kirim URL ke API, tampilkan hasil (textContent saja, tanpa innerHTML)
  api/periksa.py          fungsi Vercel: POST /api/periksa {"url": "..."}
  api/info.py             fungsi Vercel: GET /api/info
  src/layanan.py          muat model sekali per instance, bentuk JSON
  src/http_vercel.py      handler HTTP bersama, log dimatikan
  src/model_io.py         muat model, validasi fitur dan kelas phishing
  src/scoring.py          validasi input, skor, keputusan, alasan
  features.py             salinan notebook Bab 3 Cell 8, JANGAN diedit
  model_phishing.joblib   model XGBoost dari notebook Bab 5 Cell 16
  model_info.json         nama model, metrik data uji, versi library (Bab 5 Cell 16)
  golden_cases.csv        33 URL + skor notebook, hanya untuk tes (Bab 5 Cell 16)
  requirements.txt        library fungsi Vercel (versi Colab, xgboost-cpu)
  vercel.json             konfigurasi fungsi + header keamanan (CSP)
  .vercelignore           berkas yang tidak ikut deploy
  .python-version         3.13 (sama dengan Colab)
  dev_server.py           server lokal (rute sama dengan Vercel), tidak ikut deploy
  dev_windows.py          penyesuai rng_state XGBoost khusus Windows, tidak ikut deploy
  tests/                  pytest, tidak ikut deploy
```

## Keputusan desain yang tidak diatur system design

- **Font Inter** tidak diunduh dari Google Fonts, supaya halaman tidak membuat request ke pihak ketiga. Inter dipakai bila sudah terpasang, selain itu `system-ui`.
- **Header keamanan** (CSP `default-src 'self'`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`): halaman hanya memuat berkasnya sendiri.
- **Validasi ganda**: browser menolak input kosong atau lebih dari 2.048 karakter tanpa memanggil API, dan server tetap memvalidasi ulang.
- **Keluaran `extract_features`** diterima sebagai dict atau `pandas.Series` (dibaca per nama kolom), atau list sesuai `HOST_FEATURES`. Data dikirim ke model sebagai DataFrame satu baris dengan kolom persis `bundle["features"]`.
- **`extract_features` yang melempar error** pada input aneh dianggap "tidak terbaca sebagai alamat".
- **Skor di tepi ambang**: keputusan dihitung dari skor mentah tanpa pembulatan (skor 0,4996 tetap hijau). Skor tidak dikirim ke halaman.
- **Keterbatasan di halaman** mengikuti notebook, bukan kalimat system design bagian 7 ("hasil per domain jauh lebih rendah daripada pembagian acak"). Notebook Bab 4 Cell 18 mencatat selisih F1 split acak dan split per domain hanya sekitar 0,006, jadi kalimat itu tidak dipakai. Diganti dengan keterbatasan yang disebut notebook: fitur hanya dari nama host, data sekitar 2023 dan belum diuji lintas waktu, serta pengenalan IP hanya IPv4.
- **Arti 15 fitur** di halaman sama persis dengan `arti_fitur` di notebook Bab 3 Cell 17.
- **Kalimat alasan** berasal dari system design bagian 6, kecuali kalimat untuk hasil tanpa pemicu (merah: "gabungan 15 ciri nama host mirip pola URL phishing pada data latih"; hijau: "pola nama host tidak mirip phishing pada data latih. Ini tidak menjamin tautan aman."), yang disesuaikan dengan format "Berdasarkan alamat …".
- **Nama host di kalimat alasan** diambil dengan `urllib.parse.urlsplit` (mengurai teks saja, tanpa DNS).
- **Contoh perbandingan** tidak menampilkan skor, karena skor tidak boleh ditulis di kode (system design bagian 9). Penjelasannya ditulis tangan sebagai edukasi, bukan keluaran model. URL phishing di contoh dibuat-buat dan diberi label "contoh ilustrasi". Model asli memberi hasil yang sama (resmi hijau, ilustrasi merah).
- **Memori fungsi** tidak diatur di `vercel.json`; Vercel memakai bawaannya.
- **Butir keterbatasan recall** dihitung di browser dari `model_info.json` ("sekitar 36% URL phishing lolos … recall 0,6421"), jadi ikut berubah bila model diperbarui. Teks cadangan di HTML ("Model bisa melewatkan URL phishing (recall di bawah 1) dan bisa menandai situs sah.") netral dan hanya tampil bila info model gagal dimuat.
- **Semua kalimat alasan didukung data latih** (proporsi phishing 83,1–100% pada tiap pemicu, rata-rata 42,7%), dihitung di notebook Bab 5 Cell 17; rinciannya di `../CATATAN_LANJUTAN.md`. Pemicu kode negara (42,4%) dihapus.
