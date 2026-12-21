import asyncio
import os
import sys
from pathlib import Path

import pytest

os.environ["PIKPAK_THROTTLE"] = "0"
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pikpak_mcp  # noqa: E402
from fake_pikpak import FakePikPak  # noqa: E402


@pytest.fixture
def drive(monkeypatch):
    fake = FakePikPak()
    pikpak_mcp._scans.clear()
    for k in ("PIKPAK_TOKEN", "PIKPAK_WEBDAV_URL", "PIKPAK_WEBDAV_USERNAME", "PIKPAK_WEBDAV_PASSWORD"):
        monkeypatch.delenv(k, raising=False)

    async def get_client():
        return fake

    monkeypatch.setattr(pikpak_mcp, "get_client", get_client)
    return fake


def run(coro):
    return asyncio.run(coro)
