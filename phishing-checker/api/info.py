"""Vercel Python Function: GET /api/info."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.http_vercel import HandlerInfo  # noqa: E402


class handler(HandlerInfo):  # noqa: N801  (nama wajib dari Vercel)
    pass
