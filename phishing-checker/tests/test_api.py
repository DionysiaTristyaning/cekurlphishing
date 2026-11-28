"""API (/api/periksa, /api/info) lewat server lokal yang memakai handler yang sama dengan Vercel."""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from src import layanan, model_io
from tests import _palsu
from tests.conftest import BERKAS_ASLI


@pytest.fixture(scope="module")
def server():
    """Server lokal di port acak. Tanpa berkas asli, pakai model tiruan."""
    import dev_server
    simpan = dict(layanan._cache)
    if not BERKAS_ASLI:
        layanan.pakai_pratinjau(_palsu.extract_features, _palsu.bundle_palsu())
    srv = ThreadingHTTPServer(("127.0.0.1", 0), dev_server.HandlerLokal)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    layanan._cache.clear()
    layanan._cache.update(simpan)


def _minta(dasar, jalur, data=None, metode=None, mentah=None):
    badan = mentah if mentah is not None else (None if data is None else json.dumps(data).encode())
    req = urllib.request.Request(dasar + jalur, data=badan, method=metode,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def _json(dasar, jalur, data=None, **kw):
    kode, header, isi = _minta(dasar, jalur, data, **kw)
    return kode, header, json.loads(isi)


def test_periksa_ok(server):
    kode, header, d = _json(server, "/api/periksa", {"url": "https://yahoomail-107204.weeblysite.com/"})
    assert kode == 200 and d["status"] == "ok"
    assert isinstance(d["phishing"], bool)
    assert "skor" not in d and "ambang" not in d        # UI hanya merah/hijau
    assert d["host"] == "yahoomail-107204.weeblysite.com"
    assert len(d["fitur"]) == 15 and len(d["alasan"]) <= 4
    assert header["Cache-Control"] == "no-store"
    assert header["Content-Type"].startswith("application/json")


@pytest.mark.parametrize("data, status", [
    ({"url": ""}, "kosong"), ({"url": "   "}, "kosong"), ({}, "kosong"), ({"url": 123}, "kosong"),
    ({"url": "halo dunia"}, "bukan_url"), ({"url": "https://a.com/" + "x" * 2100}, "terlalu_panjang"),
])
def test_periksa_input_salah(server, data, status):
    kode, _, d = _json(server, "/api/periksa", data)
    assert kode == 200 and d["status"] == status and d["pesan"]


def test_badan_rusak(server):
    kode, _, d = _json(server, "/api/periksa", mentah=b"{bukan json")
    assert kode == 400 and d["status"] == "permintaan_rusak"
    kode, _, d = _json(server, "/api/periksa", mentah=b"\xff\xfe")
    assert kode == 400


def test_badan_terlalu_besar(server):
    kode, _, d = _json(server, "/api/periksa", mentah=b"x" * (layanan.BADAN_MAKS_BYTE + 10))
    assert kode == 413 and d["status"] == "terlalu_panjang"


def test_metode_salah(server):
    kode, header, _ = _minta(server, "/api/periksa")
    assert kode == 405 and header["Allow"] == "POST"
    kode, header, _ = _minta(server, "/api/info", {"x": 1})
    assert kode == 405 and header["Allow"] == "GET"


def test_info(server):
    kode, _, d = _json(server, "/api/info")
    assert kode == 200 and d["ambang"] == 0.5 and len(d["fitur"]) == 15
    assert d["pratinjau"] is (not BERKAS_ASLI)


def test_halaman_statis_dan_traversal(server):
    for jalur, jenis in [("/", "text/html"), ("/style.css", "text/css"), ("/app.js", "javascript")]:
        kode, header, _ = _minta(server, jalur)
        assert kode == 200 and jenis in header["Content-Type"]
    for jalur in ["/../src/layanan.py", "/..%2Fsrc%2Flayanan.py", "/tidak-ada.html"]:
        assert _minta(server, jalur)[0] == 404


def test_galat_model_jadi_500_dengan_pesan(monkeypatch):
    def gagal(**_):
        raise model_io.ModelError("Berkas model model_phishing.joblib belum ada.")
    monkeypatch.setattr(layanan, "_cache", {})
    monkeypatch.setitem(__import__("sys").modules, "features", _palsu)
    monkeypatch.setattr(model_io, "muat_bundle", gagal)
    kode, d = layanan.periksa(b'{"url": "https://a.com"}')
    assert kode == 500 and "belum ada" in d["pesan"]
    kode, d = layanan.info()
    assert kode == 500


def test_url_tidak_dicatat(server, capsys):
    rahasia = "https://rahasia-unik-12345.example.com/token"
    _json(server, "/api/periksa", {"url": rahasia})
    keluar = capsys.readouterr()
    assert rahasia not in keluar.out and rahasia not in keluar.err
