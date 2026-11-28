"""Memuat model, info model, dan memvalidasi kontrak fitur (spec bagian 3).

Fungsi di sini murni Python supaya bisa diuji dengan pytest. Model dimuat sekali
per instance di src/layanan.py.
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "model_phishing.joblib"
INFO_PATH = ROOT / "model_info.json"

KUNCI_WAJIB = ("model", "features", "nama_model", "skenario", "threshold")
KELAS_PHISHING_NOTEBOOK = 1  # Bab 3 Cell 9 notebook: phishing = 1 (kelas positif)


class ModelError(Exception):
    """Kegagalan sistem saat memuat model atau kontraknya tidak cocok."""


def muat_modul_fitur():
    """Impor features.py (salinan notebook). Tidak pernah diubah oleh aplikasi."""
    try:
        import features  # noqa: PLC0415
    except ModuleNotFoundError as e:
        if e.name == "features":
            raise ModelError(
                "Berkas features.py belum ada di folder aplikasi. "
                "Salin features.py dari notebook (Cell 19) ke folder phishing-checker/."
            ) from e
        raise
    if not hasattr(features, "extract_features") or not hasattr(features, "HOST_FEATURES"):
        raise ModelError(
            "features.py tidak memuat extract_features atau HOST_FEATURES. "
            "Pastikan berkas disalin utuh dari notebook."
        )
    return features


def muat_bundle(path: Path | None = None, host_features=None) -> dict:
    """Muat model_phishing.joblib dan validasi isinya terhadap features.HOST_FEATURES."""
    path = Path(path or MODEL_PATH)
    if not path.exists():
        raise ModelError(
            f"Berkas model {path.name} belum ada. "
            "Salin model_phishing.joblib dari notebook ke folder phishing-checker/."
        )
    try:
        bundle = joblib.load(path)
    except Exception as e:  # versi library berbeda, berkas rusak, dll.
        raise ModelError(
            f"Model gagal dimuat ({type(e).__name__}: {e}). "
            "Periksa apakah versi scikit-learn/xgboost di requirements.txt sama dengan Colab."
        ) from e

    if not isinstance(bundle, dict):
        raise ModelError("Isi model_phishing.joblib harus berupa dict (lihat spec bagian 3).")
    hilang = [k for k in KUNCI_WAJIB if k not in bundle]
    if hilang:
        raise ModelError(f"model_phishing.joblib tidak memuat kunci: {', '.join(hilang)}.")
    if not hasattr(bundle["model"], "predict_proba"):
        raise ModelError("Objek model tidak punya predict_proba.")

    if host_features is None:
        host_features = muat_modul_fitur().HOST_FEATURES
    if list(bundle["features"]) != list(host_features):
        raise ModelError(
            "Daftar fitur di model tidak sama dengan features.HOST_FEATURES "
            "(isi atau urutannya berbeda). Aplikasi dihentikan supaya tidak menebak. "
            f"Model: {list(bundle['features'])}. features.py: {list(host_features)}."
        )

    # Arah label: dataset asli memakai Phishing = 0, tetapi notebook membaliknya sebelum
    # melatih (Bab 3 Cell 9: y = (label == 0) -> phishing = 1) dan mengekspor skor dengan
    # predict_proba[:, 1] (Bab 5 Cell 16). Bundle notebook tidak punya kunci kelas_phishing,
    # jadi nilainya 1 kecuali bundle menyebut lain. test_parity memastikannya lewat golden_cases.csv.
    kelas = bundle.get("kelas_phishing", KELAS_PHISHING_NOTEBOOK)
    kelas_model = list(getattr(bundle["model"], "classes_", [0, 1]))
    if kelas not in kelas_model:
        raise ModelError(f"kelas_phishing={kelas!r} tidak ada di kelas model {kelas_model}.")
    bundle = {**bundle, "kolom_phishing": kelas_model.index(kelas)}

    ambang = bundle["threshold"]
    try:
        valid = 0 < float(ambang) < 1
    except (TypeError, ValueError):
        valid = False
    if not valid:
        raise ModelError(f"threshold tidak valid: {ambang!r}. Harus angka antara 0 dan 1.")
    return bundle


def muat_info(path: Path | None = None) -> dict | None:
    """Muat model_info.json. Mengembalikan None bila berkas belum ada."""
    path = Path(path or INFO_PATH)
    if not path.exists():
        return None
    try:
        with path.open(encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        raise ModelError(f"model_info.json tidak bisa dibaca ({e}).") from e
