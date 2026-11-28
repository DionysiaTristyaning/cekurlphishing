"""Ekstraksi fitur URL. Satu fungsi yang dipakai notebook dan prototype.

Semua fitur dihitung hanya dari teks URL (tanpa membuka halaman, tanpa WHOIS,
tanpa tabel yang dipelajari dari label), sehingga bisa direproduksi persis saat
inferensi.
"""
import math
import re
from collections import Counter
from urllib.parse import urlsplit

import pandas as pd

# kata yang sering muncul di URL phishing (daftar umum, bukan dari label dataset)
SUSPICIOUS_KW = (
    "login", "signin", "verify", "secure", "account", "update", "confirm",
    "bank", "pay", "wallet", "password", "webmail", "support", "billing",
    "invoice", "free", "bonus", "gift", "claim", "unlock", "recover",
)

# Platform hosting/pembuat situs gratis yang umum disalahgunakan (pengetahuan umum,
# bukan dipelajari dari label dataset).
FREE_HOST_RE = re.compile(
    r"(?:web\.app|firebaseapp\.com|repl\.co|github\.io|gitlab\.io|weebly\.com|"
    r"weeblysite\.com|web\.core\.windows\.net|codeanyapp\.com|netlify\.app|"
    r"vercel\.app|pages\.dev|workers\.dev|blogspot\.com|wixsite\.com|glitch\.me|"
    r"herokuapp\.com|000webhostapp\.com|ipfs\.io|s3\.amazonaws\.com|"
    r"cloudfront\.net|godaddysites\.com|square\.site|webflow\.io|framer\.app)$"
)

IP_RE = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")
CLASSIC_TLDS = {"com", "org", "net", "edu", "gov", "mil", "int"}

# 15 fitur yang berasal dari nama host saja
HOST_FEATURES = [
    "host_length", "num_subdomains", "num_labels", "longest_label_len",
    "host_digits", "host_digit_ratio", "host_hyphens", "host_entropy",
    "tld_length", "tld_is_classic", "tld_is_cc", "is_ip", "has_punycode",
    "free_host", "kw_in_host",
]


def _entropy(s: str) -> float:
    # entropi Shannon, makin acak karakternya makin tinggi
    if not s:
        return 0.0
    n = len(s)
    return -sum(c / n * math.log2(c / n) for c in Counter(s).values())


def extract_features(url: str) -> dict:
    """Hitung 15 fitur host dari satu URL mentah. Tidak pernah melempar error."""
    raw = (url or "").strip()
    # tambah skema kalau tidak ada, supaya urlsplit bisa membaca host
    s = raw if "://" in raw else "http://" + raw
    try:
        sp = urlsplit(s)
        host = (sp.hostname or "").lower()
    except ValueError:
        host = ""
    host_core = host[4:] if host.startswith("www.") else host
    labels = [x for x in host_core.split(".") if x]
    is_ip = bool(IP_RE.match(host))
    tld = labels[-1] if (len(labels) > 1 and not is_ip) else ""
    host_digits = sum(ch.isdigit() for ch in host_core)
    return {
        "host_length": len(host_core),
        "num_subdomains": 0 if is_ip else max(len(labels) - 2, 0),
        "num_labels": len(labels),
        "longest_label_len": max((len(x) for x in labels), default=0),
        "host_digits": host_digits,
        "host_digit_ratio": host_digits / max(len(host_core), 1),
        "host_hyphens": host_core.count("-"),
        "host_entropy": _entropy(host_core),
        "tld_length": len(tld),
        "tld_is_classic": int(tld in CLASSIC_TLDS),
        "tld_is_cc": int(len(tld) == 2),   # TLD 2 huruf = kode negara
        "is_ip": int(is_ip),
        "has_punycode": int("xn--" in host),
        "free_host": int(bool(FREE_HOST_RE.search(host_core))),
        "kw_in_host": sum(k in host_core for k in SUSPICIOUS_KW),
    }


def extract_many(urls) -> pd.DataFrame:
    # kolom selalu urut sama dengan HOST_FEATURES
    return pd.DataFrame([extract_features(u) for u in urls], columns=HOST_FEATURES)


if __name__ == "__main__":
    for u in ["https://www.nsf.gov", "http://royalmail.parcels-uk.info/",
              "https://yahoomail-107204.weeblysite.com/", "", "bukan url"]:
        print(u, extract_features(u))
