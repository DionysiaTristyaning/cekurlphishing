"""Aturan muat model (spec bagian 3 + kunci kelas_phishing)."""

from __future__ import annotations

import joblib
import pytest

from src import model_io
from tests import _palsu


def _simpan(tmp_path, **ubah):
    b = {k: v for k, v in _palsu.bundle_palsu().items() if k != "kolom_phishing"}
    b.update(ubah)
    b = {k: v for k, v in b.items() if v is not ...}
    path = tmp_path / "m.joblib"
    joblib.dump(b, path)
    return path


def test_bundle_valid(tmp_path):
    b = model_io.muat_bundle(_simpan(tmp_path), host_features=_palsu.HOST_FEATURES)
    assert b["kolom_phishing"] == 1


def test_tanpa_kelas_phishing_mengikuti_notebook(tmp_path):
    # bundle Bab 5 Cell 16 tidak punya kunci kelas_phishing; notebook memakai phishing = 1
    b = model_io.muat_bundle(_simpan(tmp_path, kelas_phishing=...), host_features=_palsu.HOST_FEATURES)
    assert b["kolom_phishing"] == 1


def test_kelas_phishing_tidak_ada_di_model(tmp_path):
    with pytest.raises(model_io.ModelError, match="kelas_phishing"):
        model_io.muat_bundle(_simpan(tmp_path, kelas_phishing=7), host_features=_palsu.HOST_FEATURES)


def test_kelas_phishing_nol_memakai_kolom_nol(tmp_path):
    b = model_io.muat_bundle(_simpan(tmp_path, kelas_phishing=0), host_features=_palsu.HOST_FEATURES)
    assert b["kolom_phishing"] == 0


def test_urutan_fitur_berbeda_dihentikan(tmp_path):
    terbalik = list(reversed(_palsu.HOST_FEATURES))
    with pytest.raises(model_io.ModelError, match="urutannya berbeda"):
        model_io.muat_bundle(_simpan(tmp_path, features=terbalik), host_features=_palsu.HOST_FEATURES)


def test_berkas_tidak_ada(tmp_path):
    with pytest.raises(model_io.ModelError, match="belum ada"):
        model_io.muat_bundle(tmp_path / "tidak_ada.joblib", host_features=_palsu.HOST_FEATURES)


def test_threshold_tidak_valid(tmp_path):
    with pytest.raises(model_io.ModelError, match="threshold"):
        model_io.muat_bundle(_simpan(tmp_path, threshold=1.5), host_features=_palsu.HOST_FEATURES)
