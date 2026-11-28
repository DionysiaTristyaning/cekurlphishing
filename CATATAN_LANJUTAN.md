# Catatan lanjutan: Prototype Pemeriksa URL Phishing

Terakhir diperbarui: 27-11-2026. Baca ini dulu sebelum melanjutkan.

## Posisi sekarang

- Aplikasi ada di `phishing-checker/`. Versi aktif: **HTML/CSS/JS + API Python** (`public/`, `api/`, `src/`), siap untuk Vercel.
- Notebook sudah dikirim: `Deteksi_URL_Phishing_SkenarioB (1).ipynb`. **Notebook baru berjalan sampai Bab 4 Cell 10** (bagian Logistic Regression). Bab 4 Cell 11 sampai Bab 5 belum punya output.
- `phishing-checker/features.py` **sudah ada**, diambil apa adanya dari Bab 3 Cell 8 (93 baris, sama dengan keluaran notebook).
- Semua tes lulus (69 lulus, 2 dilewati). Tes model masih memakai **model tiruan** (`tests/_palsu.py`), tetapi aturan input sudah diuji dengan `features.py` asli.
- Screenshot tampilan ada di `pratinjau_ui/` (masih versi model tiruan).
- Menjalankan lokal (model asli): `cd phishing-checker` lalu `.venv-colab\Scripts\python.exe dev_server.py`, kemudian buka http://localhost:8000. Tes: `.venv-colab\Scripts\python.exe -m pytest`.

## Temuan dari notebook (27-11-2026)

| Hal | Isi notebook | Akibat di aplikasi |
|---|---|---|
| Arah label | Bab 3 Cell 9 membalik label: **phishing = 1** (kelas positif). Bab 5 Cell 16 memakai `predict_proba[:, 1]` | Aplikasi memakai kolom 1. Pertanyaan "label dibalik atau tidak" selesai |
| Sel ekspor | Bab 5 Cell 16 sudah membuat dan mengunduh `model_phishing.joblib`, `model_info.json`, `golden_cases.csv`, `features.py` | `colab_export.py` **dihapus**. Aplikasi dan tes disesuaikan dengan format sel ini |
| Ambang | `THRESHOLD = 0.5` | Sama dengan yang tertulis di halaman |
| Model terbaik | Dipilih otomatis di Bab 5 Cell 5 (F1 validasi silang) | Belum diketahui sampai Bab 5 dijalankan |
| Versi library | Dicatat di `model_info.json` → `"versi"` | `requirements.txt` diganti setelah berkas ada |

## Keputusan yang sudah diambil

| Topik | Keputusan |
|---|---|
| Tampilan | Satu halaman: judul → Tujuan & Manfaat (dari Bab 1) → input → hasil → contoh perbandingan BRI → Cara kerja & batasan |
| Hasil | Hanya **merah** "Terindikasi phishing" / **hijau** "Tidak terindikasi phishing". **Tanpa angka skor**, tanpa bilah skor |
| Label hijau | "Tidak terindikasi phishing", bukan "aman" atau "valid" (aturan keras no. 6 system design) |
| Alasan | Kalimat "Berdasarkan alamat `host`, tautan ini terindikasi phishing karena: …", berlabel "Penjelasan perkiraan" |
| Ambang | Dari `bundle["threshold"]` (0,5), disebut di bagian Cara kerja |
| Contoh URL | Teks saja, tidak bisa diklik: resmi `https://ib.bri.co.id/` vs. phishing ilustrasi `http://bri.co.id-login.verifikasi-akun.xyz/ib/` |
| CSV / banyak URL | Dihapus |
| Tujuan & Manfaat | Diringkas dari Business Understanding (Bab 1.1-1.3) |
| Alamat IP (27-11) | **Tidak ditolak**, tetap dinilai model (fitur `is_ip`, tanda phishing klasik). Batasan IPv4 saja dan cek bentuk saja ditulis di Keterbatasan |
| Keterbatasan (27-11) | Mengikuti notebook. Kalimat spec "hasil per domain jauh lebih rendah daripada split acak" **dihapus** karena notebook Bab 4 Cell 18 mencatat selisihnya hanya ~0,006 F1 |
| Arti 15 fitur (27-11) | Disamakan persis dengan `arti_fitur` notebook Bab 3 Cell 17 |
| Alasan kode negara (28-11) | Pemicu `tld_is_cc` **dihapus** dari kalimat alasan. Crosstab data latih di Colab: phishing 42,4% (kode negara) vs 42,9% (lainnya), jadi klaim spec "lebih sering phishing" tidak didukung. Model tidak berubah |
| Bukan URL (27-11) | Ditolak bila host kurang dari 2 bagian bertitik (kecuali IP) atau mengandung spasi. Contoh: "halo dunia", "abc", "12345". Hanya validasi input; fitur dan model tidak berubah |

## Notebook lengkap (27-11-2026, `Deteksi_URL_Phishing_SkenarioB (2).ipynb`)

- Semua sel Bab 1-5 sudah berjalan. **Model terbaik: XGBoost** (seri dengan Random Forest, dipilih karena selisih latih-val lebih kecil lalu AUC lebih tinggi).
- Data uji (ambang 0,5): akurasi 0,8251 | presisi 0,9236 | recall 0,6421 | F1 0,7575 | Macro F1 0,8104 | ROC-AUC 0,8578. Target tercapai 2 dari 5 (presisi, ROC-AUC).
- Versi Colab: Python 3.13, scikit-learn 1.6.1, xgboost 3.4.1, pandas 2.2.3, numpy 2.4.6, joblib 1.6.0. Sudah dipasang di `requirements.txt`, `.python-version` = 3.13.
- `.venv-colab/` = venv lokal Python 3.13 dengan versi persis Colab, dipakai untuk tes dan server lokal. `.venv/` lama (Python 3.14: streamlit, playwright, versi library lain) **dihapus 28-11-2026** untuk hemat 715 MB; folder prototype kini ±307 MB. 71 tes tetap lulus. Bila perlu screenshot lagi, pasang playwright di `.venv-colab`.
- `model_info.json` sudah disalin dari Downloads ke `phishing-checker/`.
- Bukti untuk laporan: di notebook (Bab 4 Cell 11) teks "bukan url" diberi skor 0,424 dan teks kosong 0,991 oleh model. Karena itu aplikasi menolak input seperti ini sebelum sampai ke model.

## Deploy (28-11-2026)

- **Sudah online di Vercel: https://phishingchecker-tau.vercel.app** (proyek `phishingchecker`, tim Hobby `bookpos`, Root Directory `phishing-checker`, preset **Other**). Setiap `git push` ke `main` otomatis deploy ulang.
- Dicek: halaman tampil, `/api/info` = XGBoost, ambang 0,5, mode pratinjau mati; URL ilustrasi phishing BRI → merah, google.com → hijau, "halo dunia" → ditolak. Model dari Colab dimuat langsung di Linux (tanpa `dev_windows.py`).
- Deploy pertama gagal `LAMBDA_SIZE_EXCEEDED` (533,5 MB > 500 MB): paket `xgboost` di Linux ikut memasang library NVIDIA 205 MB. Diganti `xgboost-cpu==3.4.1` (versi sama, tanpa GPU) → ±267 MB. 71 tes + parity tetap lulus.

## Belum diputuskan / masih ditunggu

1. ~~Platform deploy~~ **Vercel** (dipilih 28-11-2026). **Bab 1 dan Bab 6 laporan perlu diubah** dari "berbasis Streamlit" menjadi aplikasi web di Vercel.
2. ~~File model~~ **selesai**: `model_phishing.joblib` dan `golden_cases.csv` sudah di `phishing-checker/`. **71 tes lulus dengan model asli**, termasuk parity (skor = notebook, toleransi 1e-6). Screenshot di `pratinjau_ui/` sudah versi model asli (7 gambar).
   - Catatan teknis: model XGBoost dari Colab (Linux) tidak bisa dimuat langsung di Windows karena format `rng_state` berbeda ("input stream corrupted"). Berkas tidak rusak. `dev_windows.py` (tidak ikut deploy) menyesuaikan hanya di Windows untuk tes dan pratinjau lokal. Di Vercel (Linux) berkas asli dimuat langsung.
   - Server lokal dengan model asli: `.venv-colab\Scripts\python.exe dev_server.py`.
3. ~~Versi library~~ selesai.
4. **Cek ulang** bahwa `https://ib.bri.co.id/` memang alamat login resmi BRI.
5. ~~Upload ke GitHub~~ **selesai 28-11-2026**: https://github.com/DionysiaTristyaning/cekurlphishing (branch `main`, 1 commit, 39 file, tanpa `.venv`). Push dilakukan pemilik proyek sendiri; Claude hanya memandu, tanpa co-author. Repo lama `phishingurlcek` sudah dihapus. Perubahan berikutnya: `git add .`, `git commit -m "..."`, `git push` (dijalankan pemilik proyek).

## Langkah berikutnya

1. Jalankan notebook sampai selesai dan kirim 3 berkas hasil Bab 5 Cell 16 (atau `.ipynb` yang sudah lengkap output-nya).
2. Ganti `requirements.txt`, jalankan tes dengan model asli (termasuk `test_parity.py`), lalu buat screenshot untuk laporan.
3. Putuskan Vercel atau Streamlit, lalu upload ke GitHub dan deploy.
