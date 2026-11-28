"""PENGGANTI SEMENTARA KHUSUS UNTUK TES. BUKAN model atau features.py yang asli.

Dipakai hanya bila features.py / model_phishing.joblib dari notebook belum ada,
supaya logika aplikasi (validasi, tingkat risiko, CSV, tampilan) tetap bisa diuji.
Tes kesamaan dengan notebook (test_parity.py) SELALU memakai berkas asli.
"""

from __future__ import annotations

import math
from urllib.parse import urlsplit

import numpy as np

HOST_FEATURES = [
    "host_length", "num_subdomains", "num_labels", "longest_label_len", "host_digits",
    "host_digit_ratio", "host_hyphens", "host_entropy", "tld_length", "tld_is_classic",
    "tld_is_cc", "is_ip", "has_punycode", "free_host", "kw_in_host",
]


def extract_features(url: str) -> dict:
    if "://" not in url:
        url = "http://" + url
    host = (urlsplit(url).hostname or "").lower().removeprefix("www.")
    labels = [x for x in host.split(".") if x] if "." in host else []
    is_ip = int(len(labels) == 4 and all(x.isdigit() for x in labels))
    digits = sum(c.isdigit() for c in host)
    freq = {c: host.count(c) for c in set(host)}
    ent = -sum(n / len(host) * math.log2(n / len(host)) for n in freq.values()) if host else 0.0
    tld = labels[-1] if labels else ""
    return {
        "host_length": len(host), "num_subdomains": max(len(labels) - 2, 0),
        "num_labels": len(labels), "longest_label_len": max((len(x) for x in labels), default=0),
        "host_digits": digits, "host_digit_ratio": digits / len(host) if host else 0.0,
        "host_hyphens": host.count("-"), "host_entropy": ent, "tld_length": len(tld),
        "tld_is_classic": int(tld in {"com", "org", "net", "edu", "gov", "mil", "int"}),
        "tld_is_cc": int(len(tld) == 2 and tld.isalpha()), "is_ip": is_ip,
        "has_punycode": int("xn--" in host),
        "free_host": int(any(s in host for s in ("weebly", "wix", "000webhost"))),
        "kw_in_host": sum(k in host for k in ("login", "verify", "bank", "mail", "secure")),
    }


class ModelPalsu:
    def predict_proba(self, X):
        z = (0.8 * X["free_host"] + 0.6 * X["kw_in_host"] + 0.15 * X["host_digits"]
             + 0.5 * X["host_hyphens"] + 1.0 * X["is_ip"] - 0.8 * X["tld_is_classic"] - 1.0)
        p = 1 / (1 + np.exp(-z.to_numpy(dtype=float)))
        return np.column_stack([1 - p, p])


def bundle_palsu() -> dict:
    return {"model": ModelPalsu(), "features": list(HOST_FEATURES), "nama_model": "PALSU",
            "skenario": "B", "threshold": 0.5, "tier_batas": [0.3, 0.7],
            "kelas_phishing": 1, "kolom_phishing": 1}
