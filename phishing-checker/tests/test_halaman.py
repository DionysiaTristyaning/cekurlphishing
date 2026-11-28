"""Pemeriksaan statis halaman public/ terhadap aturan system design."""

from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "public" / "index.html").read_text(encoding="utf-8")
JS = (ROOT / "public" / "app.js").read_text(encoding="utf-8")


def _tanpa_komentar_js(teks: str) -> str:
    teks = re.sub(r"/\*[\s\S]*?\*/", "", teks)
    return re.sub(r"(?m)^\s*//.*$|\s//\s.*$", "", teks)


def _teks_html(teks: str) -> str:
    teks = re.sub(r"<!--[\s\S]*?-->", "", teks)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", teks))


def test_urutan_bagian_satu_halaman():
    t = _teks_html(HTML)
    urutan = ["Pemeriksa URL Phishing", "Tujuan", "Manfaat", "Tempel alamat URL",
              "Contoh: halaman login yang sama", "Cara kerja & batasan", "Keterbatasan"]
    posisi = [t.index(x.replace("&", "&amp;")) if "&" in x else t.index(x) for x in urutan]
    assert posisi == sorted(posisi)


def test_tidak_ada_tautan_yang_bisa_diklik():
    """URL contoh hanya teks; tidak ada <a href> di halaman, dan JS tidak membuat <a>."""
    assert "<a " not in HTML and "href=\"http" not in HTML
    assert 'el("a"' not in JS and "createElement(\"a\")" not in JS
    assert "data-url" not in HTML


def test_contoh_banding_resmi_dan_phishing():
    t = _teks_html(HTML)
    assert "https://ib. bri.co.id /" in t or "https://ib.bri.co.id/" in t
    assert "verifikasi-akun.xyz" in t and "contoh ilustrasi" in t


def test_js_tidak_memakai_innerhtml_atau_penyimpanan():
    kode = _tanpa_komentar_js(JS)
    for terlarang in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write",
                      "localStorage", "sessionStorage", "document.cookie", "eval("):
        assert terlarang not in kode, terlarang
    assert 'method: "POST"' in kode and "?url=" not in kode


def test_kata_terlarang_hanya_dalam_penyangkalan():
    izin = ["bukan jaminan tautan aman", "tidak menjamin tautan aman", "bukan bukti pasti phishing"]
    for nama, teks in [("index.html", _teks_html(HTML)), ("app.js", _tanpa_komentar_js(JS))]:
        teks = re.sub(r"\s+", " ", teks).replace('", el("strong", {}, "bukan"), " ', "bukan ")
        teks = teks.replace("<strong>bukan</strong>", "bukan")
        for frasa in izin:
            teks = teks.replace(frasa, "")
        for kata in ("aman", "terjamin", "pasti", "peluang", "valid"):
            assert not re.search(rf"\b{kata}\b", teks, re.I), f"'{kata}' muncul di {nama}"


def test_disclaimer_ada_di_halaman_dan_kartu():
    potongan = "jaminan tautan aman, dan hasil merah bukan bukti pasti phishing"
    assert potongan in re.sub(r"\s+", " ", _teks_html(HTML))
    assert potongan in JS


def test_html_valid_dasar():
    class Cek(HTMLParser):
        def __init__(self):
            super().__init__()
            self.label_for, self.id = set(), set()

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if "id" in a:
                assert a["id"] not in self.id, f"id ganda: {a['id']}"
                self.id.add(a["id"])
            if tag == "label" and "for" in a:
                self.label_for.add(a["for"])
            assert "onclick" not in a and "style" not in a, f"atribut inline di <{tag}> (CSP)"

    c = Cek()
    c.feed(HTML)
    assert c.label_for <= c.id
    assert '<html lang="id">' in HTML


def test_vercel_json():
    cfg = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
    inc = cfg["functions"]["api/*.py"]["includeFiles"]
    for berkas in ("src/**", "features.py", "model_phishing.joblib", "model_info.json"):
        assert berkas in inc
    abaikan = (ROOT / ".vercelignore").read_text(encoding="utf-8").split()
    assert ".venv" in abaikan and "tests" in abaikan


def test_tidak_ada_angka_skor_atau_persentase():
    """Hasil hanya merah/hijau: tidak ada skor, persen, atau bilah skor."""
    kode = _tanpa_komentar_js(JS)
    teks = _teks_html(HTML)
    for terlarang in ("skor", "Skor", "persen"):
        assert terlarang not in teks, terlarang
    # Satu-satunya "%" yang boleh: statistik IMDI 2025 di bagian Manfaat.
    assert re.findall(r"[\d,]+%", teks) == ["36,3%"]
    for terlarang in ("h.skor", "Skor risiko", "bilahSkor", "persen"):
        assert terlarang not in kode, terlarang