"""Handler HTTP bersama (BaseHTTPRequestHandler) untuk Vercel dan server lokal."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler

from src import layanan

HEADER_AMAN = {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}


class HandlerDasar(BaseHTTPRequestHandler):
    """Tidak mencatat apa pun: log_message dikosongkan."""

    def log_message(self, *args) -> None:  # noqa: D401
        return

    def kirim(self, kode: int, isi: dict, izin: str = "GET, POST") -> None:
        badan = layanan.ke_json(isi)
        self.send_response(kode)
        for k, v in HEADER_AMAN.items():
            self.send_header(k, v)
        if kode == 405:
            self.send_header("Allow", izin)
        self.send_header("Content-Length", str(len(badan)))
        self.end_headers()
        self.wfile.write(badan)

    def baca_badan(self) -> bytes:
        try:
            panjang = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            panjang = 0
        # Baca maksimal sedikit di atas batas supaya badan raksasa tidak dimuat ke memori.
        return self.rfile.read(min(max(panjang, 0), layanan.BADAN_MAKS_BYTE + 1))


class HandlerPeriksa(HandlerDasar):
    def do_POST(self) -> None:  # noqa: N802
        self.kirim(*layanan.periksa(self.baca_badan()))

    def do_GET(self) -> None:  # noqa: N802
        self.kirim(405, {"status": "metode", "pesan": "Gunakan POST."}, izin="POST")


class HandlerInfo(HandlerDasar):
    def do_GET(self) -> None:  # noqa: N802
        self.kirim(*layanan.info())

    def do_POST(self) -> None:  # noqa: N802
        self.kirim(405, {"status": "metode", "pesan": "Gunakan GET."}, izin="GET")
