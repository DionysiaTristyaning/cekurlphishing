> Digantikan oleh `phishing-checker/README.md`; platform dan tampilan telah berubah.

# DESIGN SYSTEM & SPEC PROTOTYPE: Pemeriksa URL Phishing

Dokumen ini adalah sumber kebenaran untuk membangun prototype (Bab 6 laporan AM552 Data Science of IS).
Baca seluruhnya sebelum menulis kode. Kalau ada konflik antara dokumen ini dan kebiasaanmu, dokumen ini menang.

---

## 0. Aturan keras (tidak boleh dilanggar)

1. **Model dan pengolahan input harus sama dengan notebook.** Prototype memakai fungsi `extract_features` dari `features.py` APA ADANYA (jangan ditulis ulang, jangan diubah) dan model dari file `model_phishing.joblib`. Template laporan mewajibkan ini.
2. **Hanya 15 fitur `HOST_FEATURES`** yang dikirim ke model, dengan urutan kolom persis seperti `features.HOST_FEATURES`. Jangan memakai `FORM_FEATURES`, jangan menambah fitur.
3. **Jangan pernah membuka, mengunduh, atau melakukan request ke URL yang dimasukkan pengguna** (tidak ada `requests.get`, DNS lookup, WHOIS, screenshot). Prototype hanya menganalisis teks URL. Ini juga alasan keamanan: pengguna memasukkan tautan yang mungkin berbahaya.
4. **Tampilkan URL pengguna sebagai teks biasa (code), bukan tautan yang bisa diklik.**
5. **Jangan menyimpan atau mencatat (log) URL yang dimasukkan.** Tidak ada database, tidak ada analytics.
6. **Jangan pernah menulis "aman", "terjamin", atau "pasti" di antarmuka.** Skor rendah bukan jaminan aman (lihat bagian 7).
7. **Jangan mengarang angka performa.** Semua angka di halaman "Tentang model" dibaca dari `model_info.json` (bagian 3), bukan di-hardcode.
8. Seluruh teks antarmuka berbahasa Indonesia.

---

## 1. Pengguna dan kegunaan (isi Bab 6.1)

- **Pengguna:** mahasiswa, staf, atau orang awam yang menerima tautan mencurigakan (email, chat, SMS).
- **Keputusan yang dibantu:** apakah tautan perlu dicurigai sebelum diklik, dan apakah perlu dilaporkan atau diverifikasi lewat saluran resmi.
- **Bukan pengganti** antivirus, filter email, atau penilaian manusia. Ini alat bantu skrining berbasis pola teks URL.

---

## 2. Alur sistem (isi Bab 6.2)

```
Input URL (teks)
   -> validasi & pembersihan ringan (strip spasi, batas panjang)
   -> features.extract_features(url)          # 15 fitur host, dari teks saja
   -> DataFrame 1 baris, kolom = HOST_FEATURES (urutan persis)
   -> model.predict_proba(X)[:, 1]            # skor phishing 0-1
   -> tingkat risiko (Rendah / Sedang / Tinggi) dari batas skor
   -> tampilan hasil + penjelasan fitur + disclaimer
```

Platform: **Streamlit** (deploy ke Streamlit Community Cloud). File model: `model_phishing.joblib`.

---

## 3. Kontrak model (jangan diubah tanpa mengubah notebook)

File yang diberikan pemilik proyek, diletakkan di root repo:

| File | Isi |
|---|---|
| `model_phishing.joblib` | dict: `model` (estimator sklearn/xgboost dengan `predict_proba`), `features` (list 15 nama kolom), `nama_model` (str), `skenario` ("B"), `threshold` (0.5), `tier_batas` ([0.3, 0.7]) |
| `model_info.json` | metrik hasil Bab 5 untuk halaman "Tentang model" (struktur di bawah) |
| `golden_cases.csv` | kolom `url`, `skor_notebook`; dipakai uji kesamaan dengan notebook |
| `features.py` | disalin dari notebook (Cell 19), jangan diedit |

Struktur `model_info.json` (semua nilai diisi dari notebook Bab 5, boleh `null` bila belum ada):

```json
{
  "nama_model": "XGBoost",
  "skenario": "B",
  "jumlah_fitur": 15,
  "data_latih": 188086,
  "data_uji": 47284,
  "metrik_uji": {"akurasi": null, "presisi": null, "recall": null, "f1": null, "roc_auc": null},
  "pembagian_data": "per domain (domain di data uji tidak ada di data latih)",
  "sumber_data": "PhiUSIIL Phishing URL Dataset (Prasad & Chandra, 2024)"
}
```

Aturan muat: saat start, validasi bahwa `bundle["features"] == features.HOST_FEATURES`. Kalau tidak sama, tampilkan error jelas dan hentikan app (jangan menebak).

Gunakan `@st.cache_resource` untuk memuat model sekali.

---

## 4. Fitur aplikasi (isi Bab 6.3)

Satu aplikasi, dua tab ditambah satu halaman informasi.

**Tab 1: Periksa satu URL** (halaman utama)
- Satu kolom input teks (`st.text_input`), tombol "Periksa".
- Hasil: kartu tingkat risiko, skor (0-100), penjelasan singkat, tabel 15 fitur.
- Contoh URL yang bisa diklik untuk mengisi input otomatis (3 contoh dari bagian 9), supaya pengguna bisa mencoba tanpa mengetik.

**Tab 2: Periksa banyak URL (CSV)**
- Unggah CSV dengan kolom bernama `url` (huruf kecil). Batas 5.000 baris dan 5 MB.
- Hasil: tabel `url`, `skor`, `tingkat_risiko`; ringkasan jumlah per tingkat; tombol unduh CSV hasil.
- Kolom `url` tidak ada atau berkas rusak: pesan jelas, tidak crash.

**Halaman: Tentang model** (expander atau tab ketiga)
- Nama model, jumlah fitur, ukuran data, metrik uji dari `model_info.json`.
- Daftar 15 fitur dengan arti satu kalimat (bagian 8).
- Bagian "Keterbatasan" (bagian 7), selalu tampil.

---

## 5. Logika tingkat risiko

| Tingkat | Rentang skor model | Arti |
|---|---|---|
| Rendah | < 0,30 | Pola URL tidak mirip phishing pada data latih |
| Sedang | 0,30 sampai < 0,70 | Pola campuran, periksa dengan hati-hati |
| Tinggi | >= 0,70 | Pola URL mirip phishing pada data latih |

- Batas diambil dari `bundle["tier_batas"]`, bukan di-hardcode.
- Sebut angkanya **"skor risiko"**, bukan "peluang" atau "persen yakin" (skor model belum dikalibrasi).
- Tampilkan skor sebagai bilangan bulat 0-100 (skor x 100, dibulatkan), dengan keterangan "skor, bukan peluang".

---

## 6. Penjelasan hasil (tanpa bergantung library tambahan)

Untuk satu URL, tampilkan maksimal 4 "hal yang diperhatikan" berbasis aturan sederhana dari nilai fitur, dalam bahasa awam. Daftar pemicu:

| Kondisi | Kalimat |
|---|---|
| `free_host == 1` | "Alamat memakai layanan hosting/pembuat situs gratis, yang sering disalahgunakan." |
| `is_ip == 1` | "Alamat berupa angka IP, bukan nama domain." |
| `has_punycode == 1` | "Alamat memuat karakter khusus (punycode) yang bisa menyamarkan huruf." |
| `kw_in_host >= 1` | "Nama domain memuat kata yang sering dipakai pada penipuan (mis. login, verify, bank)." |
| `num_subdomains >= 2` | "Alamat punya banyak subdomain." |
| `host_digits >= 4` | "Nama domain memuat banyak angka." |
| `host_hyphens >= 2` | "Nama domain memuat banyak tanda hubung." |
| `tld_is_cc == 1` | "Akhiran domain berupa kode negara; pada data latih akhiran seperti ini lebih sering muncul pada URL phishing." |

Tidak ada pemicu: tulis "Tidak ada ciri mencolok pada nama domain. Ini tidak menjamin tautan aman."

Catatan jujur untuk dokumentasi: ini penjelasan berbasis aturan sederhana, bukan penjelasan resmi dari model. Beri label kecil "Penjelasan perkiraan". Jangan menyebutnya SHAP.

---

## 7. Keterbatasan dan disclaimer (wajib tampil)

Teks wajib di bawah setiap hasil (ukuran kecil, tidak boleh disembunyikan):

> Alat ini menilai pola teks alamat saja, tanpa membuka situs. Skor rendah **bukan** jaminan tautan aman, dan skor tinggi bukan bukti pasti phishing. Model dilatih pada dataset PhiUSIIL dan bisa keliru pada pola baru. Jika ragu, jangan masukkan data pribadi dan verifikasi lewat situs resmi.

Teks di halaman "Tentang model" (tambahan):
- Model hanya memakai 15 ciri dari nama host (bukan isi halaman).
- Hasil uji pada domain yang belum pernah dilihat model jauh lebih rendah daripada hasil pada pembagian data acak; pakai angka dari `model_info.json`.
- Model bisa melewatkan sebagian URL phishing (recall tidak sempurna) dan bisa menandai situs sah.

---

## 8. Arti 15 fitur (untuk halaman "Tentang model")

| Fitur | Arti |
|---|---|
| host_length | Panjang nama host (tanpa www) |
| num_subdomains | Jumlah subdomain |
| num_labels | Jumlah bagian nama host yang dipisah titik |
| longest_label_len | Panjang bagian nama host terpanjang |
| host_digits | Jumlah angka di nama host |
| host_digit_ratio | Porsi angka di nama host |
| host_hyphens | Jumlah tanda hubung di nama host |
| host_entropy | Keacakan huruf nama host (makin acak makin tinggi) |
| tld_length | Panjang akhiran domain (com, id, dst.) |
| tld_is_classic | 1 bila akhiran com/org/net/edu/gov/mil/int |
| tld_is_cc | 1 bila akhiran dua huruf (kode negara) |
| is_ip | 1 bila alamat berupa angka IP |
| has_punycode | 1 bila memuat "xn--" |
| free_host | 1 bila memakai layanan hosting gratis dalam daftar |
| kw_in_host | Jumlah kata mencurigakan di nama host |

---

## 9. Contoh URL untuk tombol "Coba contoh"

Gunakan contoh yang jelas fiktif atau milik instansi publik, jangan situs phishing sungguhan:

- `https://www.nsf.gov` (situs resmi)
- `http://royalmail.parcels-uk.info/` (pola mencurigakan, tanpa dikunjungi)
- `https://yahoomail-107204.weeblysite.com/` (hosting gratis + angka)

Skor tiap contoh tidak ditulis di kode; hitung saat dijalankan.

---

## 10. Design tokens

Gaya: bersih, tenang, informatif. Tanpa dekorasi berlebihan. Hanya mode terang.

**Warna**

| Token | Hex | Pakai untuk | Kontras |
|---|---|---|---|
| `page` | `#F7F8FA` | latar halaman | |
| `surface` | `#FFFFFF` | kartu, input | |
| `ink` | `#1A1F2B` | teks utama | 15,5 di atas `page` |
| `ink-muted` | `#5B6472` | teks sekunder | 5,6 di atas `page` |
| `border` | `#D9DEE7` | garis, pembatas | |
| `primary` | `#1F4FD8` | tombol utama, tautan | 6,6 dengan putih |
| `risk-low-bg` / `risk-low-ink` / `risk-low-icon` | `#E6F4EA` / `#14532D` / `#1E7B43` | tingkat Rendah | teks 8,0; ikon 4,7 |
| `risk-mid-bg` / `risk-mid-ink` / `risk-mid-icon` | `#FFF4D6` / `#7A4B00` / `#B26A00` | tingkat Sedang | teks 6,8; ikon 3,9 |
| `risk-high-bg` / `risk-high-ink` / `risk-high-icon` | `#FDE8E8` / `#8A1C1C` / `#C62828` | tingkat Tinggi | teks 7,9; ikon 4,8 |
| `neutral-bg` / `neutral-ink` | `#ECEEF2` / `#3D4452` | status tidak valid/kosong | 8,4 |

Aturan: **warna tidak boleh menjadi satu-satunya penanda.** Tiap tingkat risiko selalu memakai ikon + kata ("Rendah", "Sedang", "Tinggi") selain warna. Teks selalu memakai warna `*-ink` atau `ink`, bukan warna ikon.

**Tipografi:** `Inter`, fallback `system-ui, sans-serif`. Skala: judul halaman 28px/700, judul bagian 20px/600, isi 16px/400, keterangan 13px/400. Tinggi baris 1,5.

**Spasi dan bentuk:** satuan 4px (4, 8, 12, 16, 24, 32). Radius kartu 12px, input dan tombol 8px. Kartu: latar `surface`, garis 1px `border`, tanpa bayangan berat. Lebar konten maksimum 760px, terpusat.

**`.streamlit/config.toml`**

```toml
[theme]
base = "light"
primaryColor = "#1F4FD8"
backgroundColor = "#F7F8FA"
secondaryBackgroundColor = "#FFFFFF"
textColor = "#1A1F2B"
font = "sans serif"

[server]
maxUploadSize = 5
```

---

## 11. Komponen

**Kartu hasil (inti halaman)**
- Latar `risk-*-bg`, garis kiri 4px `risk-*-icon`, radius 12px, padding 16-24px.
- Baris atas: ikon (Rendah ✓ / Sedang ! / Tinggi ✕, dalam lingkaran) + kata tingkat (20px/700, warna `risk-*-ink`).
- Skor besar: "Skor risiko 72 / 100" dan di bawahnya keterangan 13px "skor model, bukan peluang".
- Di bawahnya: URL yang diperiksa dalam blok kode (terpotong rapi bila panjang, bisa digulir).
- Lalu daftar "Hal yang diperhatikan" (maksimal 4 butir) dan label kecil "Penjelasan perkiraan".
- Terakhir disclaimer (bagian 7).

**Bilah skor:** bilah horizontal 8px dengan tiga segmen sesuai batas (0-30, 30-70, 70-100) dan penanda posisi skor. Segmen memakai warna `risk-*-icon`; penanda berupa segitiga `ink`. Beri teks alternatif berisi tingkat dan skor.

**Tabel fitur:** `st.dataframe` dua kolom (Fitur, Nilai) dalam expander "Lihat 15 fitur yang dihitung", tertutup bawaan.

**Tombol:** "Periksa" memakai `primary` (tipe `primary` Streamlit). Unduh CSV memakai tombol sekunder.

**Pesan status:** gunakan `st.warning` untuk input salah, `st.error` hanya untuk kegagalan sistem. Pesan selalu menyebut apa yang terjadi dan apa yang harus dilakukan.

**Aksesibilitas:** urutan fokus mengikuti urutan baca; semua kontrol punya label; ikon punya teks pendamping; jangan mengandalkan hover.

---

## 12. Teks antarmuka (copy)

| Elemen | Teks |
|---|---|
| Judul | Pemeriksa URL Phishing |
| Subjudul | Periksa pola alamat tautan sebelum Anda mengkliknya. |
| Label input | Tempel alamat URL |
| Placeholder | https://contoh.com/halaman |
| Tombol | Periksa |
| Tab | Satu URL, Banyak URL (CSV), Tentang model |
| Rendah | Rendah: pola tidak mirip phishing |
| Sedang | Sedang: periksa dengan hati-hati |
| Tinggi | Tinggi: pola mirip phishing |
| Input kosong | Masukkan alamat URL terlebih dahulu. |
| Tidak mirip URL | Teks ini tidak terbaca sebagai alamat. Contoh yang benar: https://contoh.com |
| URL terlalu panjang | Alamat lebih dari 2.048 karakter, terlalu panjang untuk diperiksa. |
| CSV tanpa kolom `url` | Berkas harus punya kolom bernama `url`. |
| CSV terlalu besar | Maksimal 5.000 baris. Berkas Anda berisi {n} baris. |
| Selesai batch | Selesai memeriksa {n} URL. |

---

## 13. Validasi input dan penanganan kasus tepi

Prototype tidak boleh crash pada input apa pun.

| Input | Perilaku |
|---|---|
| Kosong atau hanya spasi | Pesan "Input kosong", jangan panggil model |
| Tanpa skema (`contoh.com/a`) | Terima dan hitung (`extract_features` menambah `http://`) |
| Lebih dari 2.048 karakter | Tolak dengan pesan |
| Mengandung spasi/baris baru di tengah | Strip tepi; bila masih ada spasi di tengah, hitung apa adanya |
| Tidak mirip URL (mis. "halo dunia") | Peringatan "tidak terbaca sebagai alamat", jangan beri skor |
| IP, punycode, karakter non-ASCII | Hitung normal |
| Satu baris CSV kosong atau rusak | Lewati, beri skor kosong dan status "tidak valid" |

Pengecekan "mirip URL": setelah `extract_features`, jika `num_labels == 0` dan `is_ip == 0`, anggap tidak valid.

---

## 14. Struktur proyek

```
phishing-checker/
  app.py                  # titik masuk Streamlit
  features.py             # salinan notebook, JANGAN diedit
  model_phishing.joblib
  model_info.json
  golden_cases.csv
  requirements.txt
  .streamlit/config.toml
  src/
    model_io.py           # muat model, validasi fitur, cache
    scoring.py            # skor, tingkat risiko, penjelasan
    ui.py                 # kartu hasil, bilah skor, tema (CSS kecil)
  tests/
    test_parity.py        # golden_cases.csv vs skor aplikasi
    test_edge_cases.py    # input kosong, rusak, ekstrem
  README.md
```

`requirements.txt`: kunci versi **sama dengan Colab notebook** untuk `scikit-learn`, `xgboost`, `pandas`, `numpy`, `joblib` (cetak versinya di notebook dengan `import sklearn, xgboost; print(sklearn.__version__, xgboost.__version__)`), ditambah `streamlit`. Versi yang berbeda bisa membuat model gagal dimuat atau memberi skor berbeda.

---

## 15. Uji (isi Bab 6.5)

Tulis dengan `pytest` dan jalankan sebelum selesai.

| Skenario | Hasil yang diharapkan |
|---|---|
| Input normal: tiap baris `golden_cases.csv` | Skor aplikasi = `skor_notebook` (toleransi 1e-6) |
| Fitur dari `extract_features` | Kolom dan urutan sama dengan `bundle["features"]` |
| Input ekstrem: URL 2.000 karakter, 50 subdomain, hanya angka | Tidak error, skor 0-1 |
| Input kosong / spasi | Pesan peringatan, tidak error |
| Teks bukan URL | Pesan "tidak terbaca sebagai alamat" |
| URL tanpa skema | Terhitung normal |
| CSV tanpa kolom `url` | Pesan jelas |
| CSV 5.001 baris | Ditolak dengan pesan |
| CSV berisi baris kosong | Baris itu berstatus "tidak valid", sisanya terproses |
| Tidak ada panggilan jaringan | Tes memblokir socket dan memastikan skor tetap keluar |

---

## 16. Kriteria selesai

- [ ] `streamlit run app.py` berjalan tanpa error pada mesin bersih (setelah `pip install -r requirements.txt`).
- [ ] Semua tes di bagian 15 lulus.
- [ ] Model, `features.py`, dan urutan fitur identik dengan notebook (tes kesamaan lulus).
- [ ] Disclaimer tampil pada setiap hasil, dan tidak ada kata "aman" sebagai klaim.
- [ ] Tidak ada request jaringan keluar saat memeriksa URL, dan URL tidak disimpan.
- [ ] Skor tidak disebut "peluang".
- [ ] README berisi cara menjalankan, cara deploy, dan tangkapan layar tiga halaman (utama, input terisi, hasil) untuk laporan.
- [ ] Siap deploy ke Streamlit Community Cloud (ukuran model < 100 MB; bila lebih besar, laporkan, jangan mengubah model sendiri).

## 17. Di luar cakupan (jangan dikerjakan)

Mengunjungi URL, cek reputasi eksternal (VirusTotal dll.), akun pengguna, penyimpanan riwayat, melatih ulang model, mengubah fitur atau ambang tingkat risiko, mode gelap, bahasa selain Indonesia.

## 18. Bila ada yang tidak jelas

Jangan menebak untuk hal yang menyangkut model, fitur, atau angka performa. Hentikan dan tanyakan kepada pemilik proyek. Untuk keputusan tampilan kecil yang tidak diatur di sini, ikuti token dan komponen di atas dan catat keputusanmu di README.
