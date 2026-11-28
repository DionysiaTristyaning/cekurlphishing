"""Bantuan KHUSUS komputer Windows untuk tes dan pratinjau lokal. TIDAK ikut deploy.

Masalah: model XGBoost dari Colab (Linux) menyimpan `rng_state` (keadaan pengacak yang
hanya dipakai saat MELATIH) dalam format pustaka C++ Linux: 625 angka desimal.
XGBoost versi Windows mengharapkan format lain (624 angka heksadesimal), sehingga
memuat model gagal dengan "input stream corrupted". Di Vercel (Linux) masalah ini
tidak ada, jadi aplikasi memuat berkas aslinya tanpa bantuan ini.

Bantuan ini hanya aktif di Windows dan hanya ketika galat itu muncul: pohon keputusan
dan parameter model dibaca utuh, lalu `rng_state` diganti dengan keadaan pengacak
Windows. Prediksi tidak memakai pengacak, jadi skor tetap sama. Buktinya: test_parity
membandingkan skor dengan golden_cases.csv dari notebook (toleransi 1e-6).
Berkas model_phishing.joblib tidak diubah.
"""

from __future__ import annotations

import json
import os
import struct

_F = {"i": ">b", "U": ">B", "I": ">h", "l": ">i", "L": ">q", "d": ">f", "D": ">d"}


def _baca_ubjson(blob: bytes):
    """Pembaca UBJSON sederhana untuk format simpanan XGBoost."""
    pos = 0

    def rd(n):
        nonlocal pos
        b = blob[pos:pos + n]
        pos += n
        return b

    def num(t):
        return struct.unpack(_F[t], rd(struct.calcsize(_F[t])))[0]

    def teks():
        return rd(num(chr(rd(1)[0]))).decode("utf-8")

    def nilai(t=None):
        t = t or chr(rd(1)[0])
        if t == "{":
            d = {}
            while chr(blob[pos]) != "}":
                k = teks()
                d[k] = nilai()
            rd(1)
            return d
        if t == "[":
            if chr(blob[pos]) == "$":
                rd(1)
                et = chr(rd(1)[0])
                rd(1)  # '#'
                return [num(et) for _ in range(num(chr(rd(1)[0])))]
            if chr(blob[pos]) == "#":
                rd(1)
                return [nilai() for _ in range(num(chr(rd(1)[0])))]
            out = []
            while chr(blob[pos]) != "]":
                out.append(nilai())
            rd(1)
            return out
        if t == "S":
            return teks()
        if t in "TF":
            return t == "T"
        if t == "Z":
            return None
        return num(t)

    return nilai()


def _rng_windows() -> str:
    import numpy as np
    from xgboost import XGBClassifier
    m = XGBClassifier(n_estimators=1, max_depth=1).fit(np.zeros((4, 1)), [0, 1, 0, 1])
    return json.loads(m.get_booster().save_config())["learner"]["generic_param"]["rng_state"]


def pasang() -> None:
    """Pasang penyesuai di Windows. Di sistem lain tidak melakukan apa-apa."""
    if os.name != "nt":
        return
    try:
        from xgboost import core
    except ImportError:
        return
    if getattr(core.Booster, "_penyesuai_windows", False):
        return
    asli = core.Booster.__setstate__

    def setstate(self, state):
        try:
            return asli(self, state)
        except core.XGBoostError as e:
            if "input stream corrupted" not in str(e) or not state.get("handle"):
                raise
        isi = _baca_ubjson(bytes(state["handle"]))
        b = core.Booster()
        b.load_model(bytearray(json.dumps(isi["Model"]).encode("utf-8")))
        isi["Config"]["learner"]["generic_param"]["rng_state"] = _rng_windows()
        b.load_config(json.dumps(isi["Config"]))
        state = {**state, "handle": b.__getstate__()["handle"]}
        return asli(self, state)

    core.Booster.__setstate__ = setstate
    core.Booster._penyesuai_windows = True
