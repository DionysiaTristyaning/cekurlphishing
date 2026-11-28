"""Server lokal untuk mencoba aplikasi tanpa Vercel.

    python dev_server.py              # pakai model asli (features.py + model_phishing.joblib)
    python dev_server.py --pratinjau  # pakai model TIRUAN dari tests/ (hanya untuk melihat tampilan)

Lalu buka http://localhost:8000. Rute sama dengan di Vercel:
    /            -> public/index.html (dan berkas statis lain di public/)
    /api/periksa -> api/periksa.py
    /api/info    -> api/info.py
"""

from __future__ import annotations

import argparse
import mimetypes
from http.server import ThreadingHTTPServer
from pathlib import Path

import dev_windows
from src import layanan

dev_windows.pasang()  # hanya berpengaruh di Windows (rng_state XGBoost dari Linux)
from src.http_vercel import HandlerDasar, HandlerInfo, HandlerPeriksa

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / "public"


class HandlerLokal(HandlerDasar):
    def _rute_api(self):
        jalur = self.path.split("?", 1)[0].rstrip("/")
        return {"/api/periksa": HandlerPeriksa, "/api/info": HandlerInfo}.get(jalur)

    def do_POST(self) -> None:  # noqa: N802
        kelas = self._rute_api()
        if kelas is None:
            return self.kirim(404, {"status": "tidak_ada", "pesan": "Rute tidak ditemukan."})
        kelas.do_POST(self)

    def do_GET(self) -> None:  # noqa: N802
        kelas = self._rute_api()
        if kelas is not None:
            return kelas.do_GET(self)
        jalur = self.path.split("?", 1)[0]
        berkas = (PUBLIC / ("index.html" if jalur in ("", "/") else jalur.lstrip("/"))).resolve()
        if not berkas.is_file() or PUBLIC.resolve() not in berkas.parents:
            return self.kirim(404, {"status": "tidak_ada", "pesan": "Berkas tidak ditemukan."})
        isi = berkas.read_bytes()
        jenis = mimetypes.guess_type(berkas.name)[0] or "application/octet-stream"
        if jenis.startswith("text/") or jenis.endswith("javascript"):
            jenis += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", jenis)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(isi)))
        self.end_headers()
        self.wfile.write(isi)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--pratinjau", action="store_true",
                   help="pakai model tiruan dari tests/ (skor tidak bermakna)")
    a = p.parse_args()
    if a.pratinjau:
        from tests import _palsu
        layanan.pakai_pratinjau(_palsu.extract_features, _palsu.bundle_palsu())
        print("MODE PRATINJAU: model tiruan, skor tidak bermakna.")
    server = ThreadingHTTPServer(("127.0.0.1", a.port), HandlerLokal)
    print(f"Buka http://localhost:{a.port}  (Ctrl+C untuk berhenti)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
