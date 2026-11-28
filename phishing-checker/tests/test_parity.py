"""Kesamaan dengan notebook (spec bagian 15). Selalu memakai berkas ASLI."""

from __future__ import annotations

import pandas as pd
import pytest

from tests.conftest import BERKAS_ASLI, ROOT

GOLDEN = ROOT / "golden_cases.csv"

perlu_asli = pytest.mark.skipif(
    not BERKAS_ASLI, reason="features.py / model_phishing.joblib dari notebook belum ada"
)


@perlu_asli
def test_urutan_fitur_sama_dengan_bundle(sumber):
    extract, bundle, _ = sumber
    import features
    assert list(bundle["features"]) == list(features.HOST_FEATURES)
    keluaran = extract("https://www.nsf.gov")
    kolom = list(keluaran.keys()) if hasattr(keluaran, "keys") else None
    if kolom is not None:
        assert set(bundle["features"]).issubset(kolom)


@perlu_asli
@pytest.mark.skipif(not GOLDEN.exists(), reason="golden_cases.csv belum ada")
def test_skor_sama_dengan_notebook(sumber):
    from src import scoring
    extract, bundle, _ = sumber
    # Format dari Bab 5 Cell 16: url, label_dataset, skor_phishing (dibulatkan 6 desimal)
    golden = pd.read_csv(GOLDEN, keep_default_na=False)
    assert {"url", "skor_phishing"}.issubset(golden.columns)
    assert len(golden) > 0
    dihitung = 0
    for url, label, skor_nb in zip(golden["url"], golden["label_dataset"], golden["skor_phishing"]):
        hasil = scoring.periksa_url(url, bundle, extract)
        if label == "-" and hasil.status in (scoring.KOSONG, scoring.BUKAN_URL):
            # 3 masukan ekstrem tanpa label ("bukan url", "", host 300 huruf): notebook tetap
            # memberi skor, aplikasi boleh menolak lebih dulu (validasi input, bukan beda model)
            continue
        assert hasil.status == scoring.OK, f"{url!r} tidak terhitung ({hasil.status})"
        assert hasil.skor == pytest.approx(float(skor_nb), abs=1e-6), url
        dihitung += 1
    assert dihitung >= 30
