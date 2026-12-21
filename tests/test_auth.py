"""登入流程：優先用快取 token，失效才用帳密登入，且只登入一次。"""
import json

import pytest
from conftest import run

import pikpak_mcp as m


class FakeApi:
    instances = []
    refresh_ok = True

    def __init__(self, username=None, password=None, encoded_token=None, device_id=None, token_refresh_callback=None, httpx_client_args=None):
        self.username, self.password, self.encoded_token = username, password, encoded_token
        self.device_id = device_id or "DEV-NEW"
        self.user_id = None
        self.logged_in = self.refreshed = False
        FakeApi.instances.append(self)

    async def login(self):
        self.logged_in = True
        self.encoded_token, self.user_id = "TOKEN-LOGIN", "U1"

    async def refresh_access_token(self):
        if not FakeApi.refresh_ok:
            raise RuntimeError("expired")
        self.refreshed = True
        self.encoded_token = "TOKEN-REFRESHED"


@pytest.fixture
def env(monkeypatch, tmp_path):
    FakeApi.instances, FakeApi.refresh_ok = [], True
    monkeypatch.setattr(m, "PikPakApi", FakeApi)
    monkeypatch.setattr(m, "_client", None)
    monkeypatch.setattr(m, "SESSION_FILE", tmp_path / "session.json")
    monkeypatch.setenv("PIKPAK_USERNAME", "me@example.com")
    monkeypatch.setenv("PIKPAK_PASSWORD", "pw")
    return tmp_path / "session.json"


def test_first_login_saves_session(env):
    c = run(m.get_client())
    assert c.logged_in
    saved = json.loads(env.read_text())
    assert saved["encoded_token"] == "TOKEN-LOGIN" and "password" not in saved


def test_cached_token_skips_login(env):
    env.write_text(json.dumps({"username": "me@example.com", "encoded_token": "OLD", "device_id": "DEV-OLD"}))
    c = run(m.get_client())
    assert c.refreshed and not c.logged_in and c.device_id == "DEV-OLD"


def test_expired_token_falls_back_to_login(env):
    env.write_text(json.dumps({"username": "me@example.com", "encoded_token": "OLD"}))
    FakeApi.refresh_ok = False
    c = run(m.get_client())
    assert c.logged_in and json.loads(env.read_text())["encoded_token"] == "TOKEN-LOGIN"


def test_other_users_session_ignored(env):
    env.write_text(json.dumps({"username": "someone@else.com", "encoded_token": "OLD"}))
    c = run(m.get_client())
    assert c.logged_in and not c.refreshed


def test_client_is_reused(env):
    async def twice():
        return await m.get_client(), await m.get_client()

    a, b = run(twice())
    assert a is b and len(FakeApi.instances) == 1
