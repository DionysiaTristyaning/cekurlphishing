"""Kasus tepi dan aturan keras (spec bagian 0, 13, 15)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from src import scoring

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("teks", ["", "   ", "\n\t ", None])
def test_input_kosong(sumber, teks):
    extract, bundle, _ = sumber
    h = scoring.periksa_url(teks, bundle, extract)
    assert h.status == scoring.KOSONG and h.skor is None
    assert scoring.PESAN[h.status] == "Masukkan alamat URL terlebih dahulu."


def test_bukan_url(sumber):
    extract, bundle, _ = sumber
    h = scoring.periksa_url("halo dunia", bundle, extract)
    assert h.status == scoring.BUKAN_URL and h.skor is None


@pytest.mark.skipif(not (ROOT / "features.py").exists(), reason="features.py dari notebook belum ada")
@pytest.mark.parametrize("teks, ditolak", [
    ("halo dunia", True), ("bukan url", True), ("abc", True), ("12345", True), ("http://", True),
    ("localhost", True), ("halo dunia.com", True), ("https://contoh .com/a b", True),
    ("https://ib.bri.co.id/", False), ("contoh.com/a", False), ("http://192.168.10.5/login", False),
    ("http://xn--pple-43d.com/", False), ("https://www.nsf.gov", False),
])
def test_aturan_bukan_alamat_dengan_features_asli(teks, ditolak):
    # memakai features.py asli (tanpa model): aturan tambahan 27-11-2026
    import features
    assert scoring.bukan_alamat(teks, features.extract_features(teks)) is ditolak


def test_terlalu_panjang(sumber):
    extract, bundle, _ = sumber
    h = scoring.periksa_url("https://a.com/" + "x" * 2100, bundle, extract)
    assert h.status == scoring.TERLALU_PANJANG and h.skor is None


@pytest.mark.parametrize("url", [
    "https://contoh.com/" + "a" * 1970,                     # sekitar 2.000 karakter
    "http://" + ".".join(["s"] * 50) + ".example.com/",       # 50 subdomain
    "http://192.168.10.5/login",                              # IP
    "1234567890",                                             # hanya angka
    "http://xn--pple-43d.com/",                               # punycode
    "https://bücher.de/katalog",                              # non-ASCII
    "contoh.com/a",                                           # tanpa skema
    "  https://www.nsf.gov  \n",                              # spasi di tepi
    "https://contoh .com/a b",                                # spasi di tengah
    "http://[::1/",                                           # IPv6 rusak
])
def test_input_ekstrem_tidak_error(sumber, url):
    extract, bundle, _ = sumber
    h = scoring.periksa_url(url, bundle, extract)
    assert h.status in (scoring.OK, scoring.BUKAN_URL)
    if h.status == scoring.OK:
        assert 0.0 <= h.skor <= 1.0
        assert 0 <= h.skor_100 <= 100
        assert h.phishing in (True, False)
        assert len(h.alasan) <= 4
        assert h.host


def test_tanpa_skema_terhitung(sumber):
    extract, bundle, _ = sumber
    assert scoring.periksa_url("contoh.com/a", bundle, extract).status == scoring.OK


class _SkorTetap:
    def __init__(self, p):
        self.p = p

    def predict_proba(self, X):
        return np.array([[1 - self.p, self.p]] * len(X))


@pytest.mark.parametrize("p, ambang, phishing", [
    (0.49, 0.5, False), (0.50, 0.5, True), (0.99, 0.5, True), (0.0, 0.5, False),
    (0.6, 0.7, False),                                    # ambang dari bundle, tidak di-hardcode
])
def test_keputusan_dari_threshold_bundle(sumber, p, ambang, phishing):
    extract, bundle, _ = sumber
    b = {**bundle, "model": _SkorTetap(p), "threshold": ambang}
    h = scoring.periksa_url("https://www.nsf.gov", b, extract)
    assert h.phishing is phishing


def test_alasan_maksimal_empat():
    semua = {"free_host": 1, "is_ip": 1, "has_punycode": 1, "kw_in_host": 2, "num_subdomains": 3,
             "host_digits": 5, "host_hyphens": 3, "tld_is_cc": 1}
    assert len(scoring.alasan(semua)) == 4
    assert scoring.alasan({}) == []


def test_akhiran_kode_negara_bukan_alasan():
    # Data latih: phishing 42,4% (kode negara) vs 42,9% (lainnya) -> tidak dijadikan alasan
    assert scoring.alasan({"tld_is_cc": 1}) == []
    assert not any("kode negara" in kalimat for _, kalimat in scoring.PEMICU)


def test_ambil_host():
    assert scoring.ambil_host("https://www.nsf.gov/a?b=1") == "www.nsf.gov"
    assert scoring.ambil_host("contoh.com/a") == "contoh.com"
    assert scoring.ambil_host("http://[::1/") == "http://[::1/"      # rusak: kembali ke teks asli


# ------------------------------------------------------------------ aturan keras
def test_tidak_ada_panggilan_jaringan(sumber, tanpa_jaringan):
    extract, bundle, _ = sumber
    for url in ["http://royalmail.parcels-uk.info/", "https://www.nsf.gov", "http://192.168.1.1/"]:
        h = scoring.periksa_url(url, bundle, extract)
        assert h.status == scoring.OK and 0 <= h.skor <= 1


def test_tidak_ada_library_jaringan_di_kode_aplikasi():
    for berkas in [*map(str, (ROOT / "src").glob("*.py")), *map(str, (ROOT / "api").glob("*.py"))]:
        teks = (ROOT / berkas).read_text(encoding="utf-8")
        for terlarang in ("requests", "urllib.request", "httpx", "socket", "whois", "aiohttp"):
            assert f"import {terlarang}" not in teks and f"from {terlarang}" not in teks, berkas
