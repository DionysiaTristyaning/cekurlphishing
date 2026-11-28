"""Vercel Python Function: POST /api/periksa  badan {"url": "..."}."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.http_vercel import HandlerPeriksa  # noqa: E402


class handler(HandlerPeriksa):  # noqa: N801  (nama wajib dari Vercel)
    pass
