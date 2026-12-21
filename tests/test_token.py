"""個人訪問令牌登入與 pikpak_status。"""
import base64
import json
import time

import pytest
from conftest import run
from mcp.server.mcpserver.exceptions import ToolError
from pikpakapi.PikpakException import PikpakException

import pikpak_mcp as m


def make_jwt(exp_offset=3600, sub="USER1", scope="files:read files:write"):
    def enc(d):
        return base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("=")

    return f"{enc({'alg': 'RS256'})}.{enc({'sub': sub, 'exp': int(time.time()) + exp_offset, 'scope': scope})}.sig"


@pytest.fixture
def clean(monkeypatch):
    for k in ("PIKPAK_TOKEN", "PIKPAK_USERNAME", "PIKPAK_PASSWORD",
              "PIKPAK_WEBDAV_URL", "PIKPAK_WEBDAV_USERNAME", "PIKPAK_WEBDAV_PASSWORD"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(m, "_client", None)
    monkeypatch.setattr(m, "_dav", None)
    return monkeypatch


def test_token_client_headers(clean):
    tok = make_jwt()
    clean.setenv("PIKPAK_TOKEN", tok)
    c = run(m.get_client())
    assert isinstance(c, m.TokenPikPakApi)
    h = c.get_headers()
    assert h["Authorization"] == f"Bearer {tok}" and len(h["X-Device-Id"]) == 32
    assert c.user_id == "USER1"
    assert run(m.get_client()) is c  # 重複使用


def test_token_preferred_over_password(clean):
    clean.setenv("PIKPAK_TOKEN", make_jwt())
    clean.setenv("PIKPAK_USERNAME", "a")
    clean.setenv("PIKPAK_PASSWORD", "b")
    assert isinstance(run(m.get_client()), m.TokenPikPakApi)


def test_token_enables_api_mode(clean):
    clean.setenv("PIKPAK_TOKEN", make_jwt())
    clean.setenv("PIKPAK_WEBDAV_URL", "https://dav.example.com")
    clean.setenv("PIKPAK_WEBDAV_USERNAME", "u")
    clean.setenv("PIKPAK_WEBDAV_PASSWORD", "p")
    assert m._api_configured() and not m._use_dav()


def test_expired_token(clean):
    clean.setenv("PIKPAK_TOKEN", make_jwt(exp_offset=-60))
    with pytest.raises(ToolError, match="已在 .* 過期"):
        run(m.pikpak_quota())


def test_malformed_token(clean):
    clean.setenv("PIKPAK_TOKEN", "not-a-jwt")
    with pytest.raises(ToolError, match="格式不對"):
        run(m.pikpak_quota())


def test_rejected_token_message(clean):
    c = m.TokenPikPakApi(make_jwt())
    with pytest.raises(PikpakException, match="重新建立"):
        run(c.refresh_access_token())


def test_missing_everything_mentions_token(clean):
    with pytest.raises(ToolError, match="PIKPAK_TOKEN"):
        run(m.pikpak_quota())


def test_status_token_mode(clean):
    tok = make_jwt()
    clean.setenv("PIKPAK_TOKEN", tok)

    async def fake_list(self, **kw):
        return {"files": []}

    clean.setattr(m.TokenPikPakApi, "file_list", fake_list)
    r = run(m.pikpak_status())
    assert r["api"]["mode"] == "token" and r["api"]["ok"] and r["api"]["expires"]
    assert r["available"]["搜尋、總覽、找重複檔、大檔案排行、整理、批次改名"]
    assert not r["available"]["上傳、掛載磁碟機、播放清單"]
    assert tok not in json.dumps(r, ensure_ascii=False)
    assert any("WebDAV" in h for h in r["next_steps"])


def test_status_reports_failure(clean):
    clean.setenv("PIKPAK_TOKEN", make_jwt())

    async def boom(self, **kw):
        raise PikpakException("401 unauthenticated")

    clean.setattr(m.TokenPikPakApi, "file_list", boom)
    r = run(m.pikpak_status())
    assert r["api"]["ok"] is False and "401" in r["api"]["error"]
    assert not r["available"]["空間、離線下載、分享、星號、垃圾桶"]


def test_status_nothing_configured(clean):
    r = run(m.pikpak_status(check=False))
    assert r["api"]["mode"] is None and not r["webdav"]["configured"]
    assert len(r["next_steps"]) == 2
