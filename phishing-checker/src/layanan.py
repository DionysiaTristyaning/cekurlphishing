"""Lapisan layanan bersama untuk API Vercel (api/*.py) dan server lokal (dev_server.py).

- Model dimuat sekali per instance (cache modul).
- URL hanya ada di memori selama satu request: tidak disimpan, tidak dicatat (log),
  tidak dibuka. URL dikirim lewat badan POST, bukan query string, supaya tidak
  ikut tercatat di log akses platform.
"""

from __future__ import annotations

import json

from src import model_io, scoring

BADAN_MAKS_BYTE = 16 * 1024

_cache: dict = {}


def pakai_pratinjau(extract_fn, bundle) -> None:
    """Hanya untuk dev_server.py --pratinjau: pakai model tiruan, ditandai di /api/info."""
    _cache.update(extract=extract_fn, bundle=bundle, pratinjau=True)


def _sumber():
    if "bundle" not in _cache:
        fitur = model_io.muat_modul_fitur()
        _cache.update(extract=fitur.extract_features,
                      bundle=model_io.muat_bundle(host_features=fitur.HOST_FEATURES),
                      pratinjau=False)
    return _cache["extract"], _cache["bundle"]


def _galat_sistem(e: Exception) -> tuple[int, dict]:
    return 500, {"status": "galat", "pesan": f"Aplikasi belum bisa dipakai. {e}"}


def periksa(badan: bytes) -> tuple[int, dict]:
    """POST /api/periksa dengan badan JSON {"url": "..."}."""
    if len(badan) > BADAN_MAKS_BYTE:
        return 413, {"status": scoring.TERLALU_PANJANG, "pesan": scoring.PESAN[scoring.TERLALU_PANJANG]}
    try:
        data = json.loads(badan.decode("utf-8") or "{}")
        url = data.get("url", "") if isinstance(data, dict) else ""
    except (UnicodeDecodeError, json.JSONDecodeError):
        return 400, {"status": "permintaan_rusak",
                     "pesan": "Permintaan tidak terbaca. Muat ulang halaman lalu coba lagi."}
    if not isinstance(url, str):
        url = ""
    try:
        extract, bundle = _sumber()
    except model_io.ModelError as e:
        return _galat_sistem(e)

    h = scoring.periksa_url(url, bundle, extract)
    if h.status != scoring.OK:
        return 200, {"status": h.status, "pesan": scoring.PESAN[h.status]}
    return 200, {
        "status": scoring.OK,
        "url": h.url,
        "host": h.host,
        "phishing": h.phishing,          # skor sengaja tidak dikirim: UI hanya merah/hijau
        "alasan": h.alasan,
        "fitur": [{"nama": k, "nilai": _angka(v)} for k, v in h.fitur.items()],
    }


def info() -> tuple[int, dict]:
    """GET /api/info: ambang, daftar fitur, dan isi model_info.json."""
    try:
        _, bundle = _sumber()
        isi = model_io.muat_info()
    except model_io.ModelError as e:
        return _galat_sistem(e)
    return 200, {
        "status": scoring.OK,
        "pratinjau": _cache.get("pratinjau", False),
        "ambang": float(bundle["threshold"]),
        "fitur": list(bundle["features"]),
        "model_info": isi,
    }


def _angka(v):
    """Nilai fitur (numpy/int/float/bool) -> tipe JSON."""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v)
    return int(f) if f.is_integer() else round(f, 6)


def ke_json(isi: dict) -> bytes:
    return json.dumps(isi, ensure_ascii=False).encode("utf-8")
