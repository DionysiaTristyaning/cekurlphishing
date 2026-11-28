"""Validasi input, skor, keputusan merah/hijau, dan alasan (spec bagian 2, 6, 13).

Tidak ada akses jaringan di modul ini: URL hanya diperlakukan sebagai teks.
Fungsi ekstraksi fitur (features.extract_features) dikirim sebagai argumen
supaya alurnya persis sama dengan notebook dan mudah diuji.

Perubahan dari system design (disetujui pemilik proyek, 2026-11-26):
hasil berupa dua kelas memakai bundle["threshold"], bukan tiga tingkat.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from urllib.parse import urlsplit  # hanya mengurai teks, tidak membuka koneksi

import pandas as pd

PANJANG_MAKS = 2048

# Status hasil
OK = "ok"
KOSONG = "kosong"
TERLALU_PANJANG = "terlalu_panjang"
BUKAN_URL = "bukan_url"

PESAN = {
    KOSONG: "Masukkan alamat URL terlebih dahulu.",
    BUKAN_URL: "Teks ini tidak terbaca sebagai alamat. Contoh yang benar: https://contoh.com",
    TERLALU_PANJANG: "Alamat lebih dari 2.048 karakter, terlalu panjang untuk diperiksa.",
}

# Spec bagian 6: urutan = prioritas, maksimal 4 butir.
PEMICU: list[tuple[Callable[[Mapping], bool], str]] = [
    (lambda f: f.get("free_host", 0) == 1,
     "Alamat memakai layanan hosting/pembuat situs gratis, yang sering disalahgunakan."),
    (lambda f: f.get("is_ip", 0) == 1,
     "Alamat berupa angka IP, bukan nama domain."),
    (lambda f: f.get("has_punycode", 0) == 1,
     "Alamat memuat karakter khusus (punycode) yang bisa menyamarkan huruf."),
    (lambda f: f.get("kw_in_host", 0) >= 1,
     "Nama domain memuat kata yang sering dipakai pada penipuan (mis. login, verify, bank)."),
    (lambda f: f.get("num_subdomains", 0) >= 2,
     "Alamat punya banyak subdomain."),
    (lambda f: f.get("host_digits", 0) >= 4,
     "Nama domain memuat banyak angka."),
    (lambda f: f.get("host_hyphens", 0) >= 2,
     "Nama domain memuat banyak tanda hubung."),
    # Pemicu tld_is_cc dari spec dihapus (28-11-2026, disetujui pemilik proyek):
    # crosstab di Colab menunjukkan proporsi phishing pada data latih 42,4% untuk akhiran
    # kode negara vs 42,9% untuk lainnya, jadi klaim "lebih sering phishing" tidak didukung data.
    # Fitur tld_is_cc tetap dipakai model; hanya kalimat alasannya yang dihapus.
]
MAKS_ALASAN = 4


@dataclass
class Hasil:
    url: str
    status: str
    host: str = ""
    skor: float | None = None
    phishing: bool | None = None
    fitur: dict = field(default_factory=dict)
    alasan: list[str] = field(default_factory=list)

    @property
    def skor_100(self) -> int | None:
        return None if self.skor is None else skor_ke_100(self.skor)


def skor_ke_100(skor: float) -> int:
    return int(round(float(skor) * 100))


def alasan(fitur: Mapping) -> list[str]:
    return [kalimat for cek, kalimat in PEMICU if cek(fitur)][:MAKS_ALASAN]


def _host_mentah(url: str) -> str:
    """Nama host dari teks URL, kosong bila tidak terbaca (penguraian teks saja, tanpa DNS)."""
    teks = url if "://" in url else "http://" + url
    try:
        return urlsplit(teks).hostname or ""
    except ValueError:
        return ""


def ambil_host(url: str) -> str:
    return _host_mentah(url) or url


def bukan_alamat(url: str, fitur: Mapping) -> bool:
    """Validasi input sebelum model dipanggil. Tidak mengubah fitur atau model.

    Spec bagian 13 hanya menolak num_labels == 0. Dengan features.py asli, teks seperti
    "halo dunia" atau "abc" tetap punya satu label, jadi aturan ditambah (disetujui
    pemilik proyek, 27-11-2026): host harus punya minimal 2 bagian bertitik (atau berupa
    alamat IP) dan tidak boleh mengandung spasi.
    """
    if fitur.get("is_ip", 0) == 1:
        return False
    if fitur.get("num_labels", 0) < 2:
        return True
    return any(ch.isspace() for ch in _host_mentah(url))


def bersihkan(url) -> str:
    if url is None:
        return ""
    try:
        if pd.isna(url):
            return ""
    except (TypeError, ValueError):
        pass
    return str(url).strip()


def _ke_dict(fitur_mentah, daftar_fitur: Sequence[str]) -> dict:
    """Ubah keluaran extract_features menjadi dict {nama_fitur: nilai}."""
    if isinstance(fitur_mentah, pd.DataFrame):
        fitur_mentah = fitur_mentah.iloc[0]
    if isinstance(fitur_mentah, (Mapping, pd.Series)):
        return {k: fitur_mentah[k] for k in daftar_fitur}
    if isinstance(fitur_mentah, Sequence) and len(fitur_mentah) == len(daftar_fitur):
        return dict(zip(daftar_fitur, fitur_mentah))
    raise TypeError(f"Keluaran extract_features tidak dikenali: {type(fitur_mentah).__name__}")


def periksa_url(url, bundle: dict, extract_fn) -> Hasil:
    """Alur penuh untuk satu URL (spec bagian 2)."""
    daftar = bundle["features"]
    teks = bersihkan(url)
    if not teks:
        return Hasil(url=teks, status=KOSONG)
    if len(teks) > PANJANG_MAKS:
        return Hasil(url=teks, status=TERLALU_PANJANG)
    try:
        fitur = _ke_dict(extract_fn(teks), daftar)
    except Exception:  # input aneh tidak boleh membuat aplikasi crash
        return Hasil(url=teks, status=BUKAN_URL)
    if bukan_alamat(teks, fitur):
        return Hasil(url=teks, status=BUKAN_URL, fitur=fitur)

    X = pd.DataFrame([fitur], columns=list(daftar))
    # kolom_phishing diisi model_io dari bundle["kelas_phishing"] + model.classes_
    skor = float(bundle["model"].predict_proba(X)[:, bundle["kolom_phishing"]][0])
    return Hasil(url=teks, status=OK, host=ambil_host(teks), skor=skor,
                 phishing=skor >= float(bundle["threshold"]), fitur=fitur, alasan=alasan(fitur))
