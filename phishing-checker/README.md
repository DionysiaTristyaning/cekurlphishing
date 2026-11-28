# Pemeriksa URL Phishing

Prototype Bab 6 laporan AM552 Data Science of IS. Aplikasi web satu halaman ini menilai **pola teks** alamat URL dengan model dari notebook (skenario B, 15 fitur host). Deploy ke **Vercel**: halaman statis di `public/` dan fungsi Python di `api/`.

Aplikasi tidak pernah membuka, mengunduh, atau mencari URL yang dimasukkan. URL juga tidak disimpan atau dicatat: URL dikirim lewat badan POST (bukan query string), log server dimatikan, dan halaman tidak memakai cookie atau localStorage.

Spesifikasi awal ada di `../systemdesign.md.md`, dengan perubahan di bawah ini.

## Perubahan dari system design (disetujui pemilik proyek, 26-11-2026)

| System design | Sekarang | Alasan |
|---|---|---|
| Platform Streamlit, deploy ke Streamlit Community Cloud | **HTML/CSS/JS + fungsi Python di Vercel** | Pemilik proyek lebih paham Vercel dan template tidak mewajibkan Streamlit. **Bab 1 dan Bab 6 laporan perlu diubah** (saat ini menulis "berbasis Streamlit"). |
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

Label hijau sengaja **bukan** "valid" atau "aman", karena skor rendah tidak menjamin tautan aman (aturan keras no. 6).

## Status

| Bagian | Status |
|---|---|
| Halaman (`public/`), API (`api/`), logika (`src/`) | Selesai |
| Tes (`tests/`) | Lulus dengan **pengganti tes** (model tiruan) karena model belum ada |
| `features.py` | **Sudah ada.** Diambil apa adanya dari notebook Bab 3 Cell 8 (93 baris, sama dengan keluaran notebook) |
| `model_phishing.joblib`, `model_info.json`, `golden_cases.csv` | **Sudah ada** (XGBoost, dari notebook Bab 5 Cell 16). 71 tes lulus dengan model asli, termasuk parity |
| Model XGBoost di Windows | Model dari Colab (Linux) menyimpan `rng_state` dalam format yang tidak terbaca XGBoost Windows. `dev_windows.py` (hanya tes dan `dev_server.py`, tidak ikut deploy) mengganti `rng_state` saat memuat di Windows. Prediksi tidak memakai pengacak; test_parity membuktikan skor tetap sama. Di Vercel (Linux) tidak diperlukan |
| Versi library di `requirements.txt` | **Sudah sama dengan Colab** (Python 3.13). Tes parity memakai `.venv-colab/` dengan versi yang sama |
| URL resmi BRI di contoh perbandingan (`https://ib.bri.co.id/`) | Perlu dicek ulang oleh pemilik proyek |

Tanpa berkas notebook, API menjawab galat 500 dengan pesan yang menyebut berkas mana yang kurang, dan halaman menampilkannya. Aplikasi tidak menebak.

## Langkah melengkapi (wajib sebelum deploy)

1. **Di Colab**, jalankan seluruh notebook (**Runtime → Run all**) sampai sel terakhir, Bab 5 Cell 16 "Menyimpan Model dan Berkas untuk Prototype". Sel itu sudah membuat dan mengunduh `model_phishing.joblib`, `model_info.json`, `golden_cases.csv`, dan `features.py`. Tidak perlu menambah sel baru.
2. Taruh `model_phishing.joblib`, `model_info.json`, dan `golden_cases.csv` di folder `phishing-checker/`. `features.py` hasil unduhan boleh menimpa yang ada (isinya sama).
3. Ganti versi di `requirements.txt` dengan isi `"versi"` di `model_info.json`.
4. Jalankan tes. `test_parity.py` sekarang ikut berjalan dan membandingkan skor aplikasi dengan `skor_phishing` di `golden_cases.csv` (toleransi 1e-6).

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
- `Sumber uji: features.py + model_phishing.joblib ASLI`: hasil ini yang dilaporkan di Bab 6.5.
- `Sumber uji: PENGGANTI TES`: berkas notebook belum ada. `test_parity.py` dilewati. **Jangan laporkan hasil ini sebagai hasil model.**

| Berkas tes | Isi |
|---|---|
| `test_parity.py` | Skor = `golden_cases.csv` (toleransi 1e-6), urutan fitur = `bundle["features"]` |
| `test_edge_cases.py` | Aturan "bukan alamat" dengan `features.py` asli, input kosong, bukan URL, terlalu panjang, ekstrem (2.000 karakter, 50 subdomain, angka saja, IP, punycode, non-ASCII), tanpa skema, keputusan dari `threshold`, socket diblokir, tidak ada library jaringan |
| `test_model_io.py` | Tanpa `kelas_phishing` memakai kelas 1 (notebook), kelas yang tidak ada di model dihentikan, urutan fitur berbeda dihentikan, `threshold` tidak valid |
| `test_api.py` | `/api/periksa` dan `/api/info` lewat HTTP: JSON, input salah, badan rusak/terlalu besar, metode salah, path traversal, galat model jadi 500, URL tidak tercetak ke log |
| `test_halaman.py` | Urutan bagian, tidak ada tautan yang bisa diklik, contoh perbandingan ada, JS tanpa `innerHTML`/penyimpanan, kata "aman"/"pasti"/"peluang"/"valid" hanya dalam penyangkalan, disclaimer ada, HTML tanpa atribut inline (CSP), `vercel.json` memuat berkas model |

## Deploy ke Vercel

1. Unggah folder `phishing-checker/` ke repositori GitHub, termasuk keempat berkas notebook. `.venv-colab/` jangan ikut (sudah ada di `.gitignore`).
2. Di https://vercel.com/new, impor repositori. Bila `phishing-checker/` bukan akar repo, isi **Root Directory** = `phishing-checker`. **Framework Preset**: Other. Build Command dan Output Directory biarkan kosong.
3. Klik **Deploy**. Vercel memasang `requirements.txt` untuk fungsi `api/*.py` dan menyajikan `public/` sebagai halaman.
4. Buka URL hasil deploy, lalu coba satu URL.

Catatan ukuran: library model terpasang sekitar 410 MB di Linux (scipy, pandas, scikit-learn, numpy, xgboost). Batas fungsi Python Vercel saat ini 500 MB. Bila deploy gagal karena ukuran: (a) bila model terbaik bukan XGBoost, hapus `xgboost` dari `requirements.txt`; (b) bila XGBoost, ganti `xgboost` dengan `xgboost-cpu` versi yang sama (sekitar 60 MB lebih kecil). Jangan mengubah modelnya.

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
  dev_server.py           server lokal (rute sama dengan Vercel)
  features.py             salinan notebook Bab 3 Cell 8, JANGAN diedit
  model_phishing.joblib   [belum ada] dari notebook Bab 5 Cell 16
  model_info.json         [belum ada] dari notebook Bab 5 Cell 16
  golden_cases.csv        [belum ada] dari notebook Bab 5 Cell 16 (hanya untuk tes)
  requirements.txt        library fungsi Vercel
  vercel.json             konfigurasi fungsi + header keamanan (CSP)
  .vercelignore           berkas yang tidak ikut deploy
  .python-version         3.12 (sama dengan Colab)
  tests/                  pytest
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
- **Nama host di kalimat alasan** diambil dengan `urllib.parse.urlsplit` (mengurai teks saja, tanpa DNS).
- **Contoh perbandingan** tidak menampilkan skor, karena skor tidak boleh ditulis di kode (system design bagian 9). Penjelasannya ditulis tangan sebagai edukasi, bukan keluaran model. URL phishing di contoh dibuat-buat dan diberi label "contoh ilustrasi".

## Yang perlu dicek setelah berkas asli terpasang

- `test_parity.py` lulus (bukti skor aplikasi sama dengan notebook dan arah label benar).
- Bagian "Model dan hasil pengujian" di halaman menampilkan angka yang sama dengan Bab 5 Cell 13 dan 15.
