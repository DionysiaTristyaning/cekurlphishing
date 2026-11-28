from __future__ import annotations

import socket
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import dev_windows  # noqa: E402  hanya berpengaruh di Windows, lihat docstring-nya

dev_windows.pasang()

BERKAS_ASLI = all((ROOT / f).exists() for f in ("features.py", "model_phishing.joblib"))


@pytest.fixture(scope="session")
def sumber():
    """(extract_features, bundle, asli?) - pakai berkas notebook bila ada, selain itu pengganti tes."""
    if BERKAS_ASLI:
        from src import model_io
        fitur = model_io.muat_modul_fitur()
        return fitur.extract_features, model_io.muat_bundle(host_features=fitur.HOST_FEATURES), True
    from tests import _palsu
    return _palsu.extract_features, _palsu.bundle_palsu(), False


@pytest.fixture
def tanpa_jaringan(monkeypatch):
    """Gagalkan semua upaya membuka koneksi jaringan."""
    def tolak(*a, **k):
        raise AssertionError("Aplikasi mencoba membuka koneksi jaringan")
    monkeypatch.setattr(socket, "socket", tolak)
    monkeypatch.setattr(socket, "create_connection", tolak)
    monkeypatch.setattr(socket, "getaddrinfo", tolak)
    monkeypatch.setattr(socket, "gethostbyname", tolak)


def pytest_report_header(config):
    if BERKAS_ASLI:
        return "Sumber uji: features.py + model_phishing.joblib ASLI"
    return "Sumber uji: PENGGANTI TES (berkas notebook belum ada; test_parity dilewati)"
