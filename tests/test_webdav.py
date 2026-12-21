"""WebDAV：只有 WebDAV 帳密時的瀏覽／搬移、本機上傳下載、掛載、串流。"""
import pytest
from conftest import run
from fake_dav import FakeDav
from mcp.server.mcpserver.exceptions import ToolError

import pikpak_mcp as m

URL = "https://dav.example.com/dav"


@pytest.fixture
def dav(monkeypatch):
    fake = FakeDav(prefix="/dav", user="u", password="s3cret")
    monkeypatch.delenv("PIKPAK_USERNAME", raising=False)
    monkeypatch.delenv("PIKPAK_TOKEN", raising=False)
    monkeypatch.delenv("PIKPAK_PASSWORD", raising=False)
    monkeypatch.setenv("PIKPAK_WEBDAV_URL", URL)
    monkeypatch.setenv("PIKPAK_WEBDAV_USERNAME", "u")
    monkeypatch.setenv("PIKPAK_WEBDAV_PASSWORD", "s3cret")
    monkeypatch.setattr(m, "_client", None)
    monkeypatch.setattr(m, "_dav", m.Dav(URL, "u", "s3cret", transport=fake.transport()))
    fake.add("/電影/沙丘 2.mkv", b"A" * 100)
    fake.add("/電影/Dune.mp4", b"B" * 10)
    fake.add("/電影/海報.jpg", b"C")
    fake.add("/電影/續集/3.mkv", b"D" * 5)
    fake.add("/空的", folder=True)
    return fake


def test_mode_selection(dav, monkeypatch):
    assert m._use_dav()
    monkeypatch.setenv("PIKPAK_USERNAME", "a")
    monkeypatch.setenv("PIKPAK_PASSWORD", "b")
    assert not m._use_dav()  # 有主帳號時以 API 為主


def test_list_via_dav(dav):
    r = run(m.pikpak_list("/電影"))
    assert [i["name"] for i in r["items"]] == ["續集", "Dune.mp4", "沙丘 2.mkv", "海報.jpg"]
    assert r["items"][0]["type"] == "folder"
    r = run(m.pikpak_list("/電影", sort_by="size", only="files"))
    assert r["items"][0]["name"] == "沙丘 2.mkv" and r["items"][0]["category"] == "影片"
    assert r["items"][0]["path"] == "/電影/沙丘 2.mkv"


def test_list_missing_path(dav):
    with pytest.raises(ToolError, match="找不到路徑：/不存在"):
        run(m.pikpak_list("/不存在"))


def test_wrong_password(dav, monkeypatch):
    monkeypatch.setattr(m, "_dav", m.Dav(URL, "u", "wrong", transport=dav.transport()))
    with pytest.raises(ToolError, match="401"):
        run(m.pikpak_list("/"))


def test_file_info_via_dav(dav):
    r = run(m.pikpak_file_info("/電影/Dune.mp4"))
    assert r["size_bytes"] == 10 and r["via"] == "webdav" and r["modified"] == "2026-01-02T00:00:00Z"


def test_create_rename_move_copy(dav):
    run(m.pikpak_create_folder("/整理/影片"))
    assert "/整理/影片" in dav.dirs
    run(m.pikpak_rename("/電影/Dune.mp4", "沙丘.mp4"))
    assert "/電影/沙丘.mp4" in dav.files and "/電影/Dune.mp4" not in dav.files
    run(m.pikpak_move(["/電影/續集"], "/整理/影片"))
    assert "/整理/影片/續集/3.mkv" in dav.files and "/電影/續集" not in dav.dirs
    run(m.pikpak_copy(["/電影/海報.jpg"], "/備份"))
    assert "/備份/海報.jpg" in dav.files and "/電影/海報.jpg" in dav.files


def test_move_conflict_and_self(dav):
    dav.add("/整理/Dune.mp4", b"z")
    with pytest.raises(ToolError, match="同名"):
        run(m.pikpak_move(["/電影/Dune.mp4"], "/整理"))
    with pytest.raises(ToolError, match="自己"):
        run(m.pikpak_move(["/電影"], "/電影/續集"))


def test_api_only_tools_explain(dav):
    with pytest.raises(ToolError, match="只有 PikPak API"):
        run(m.pikpak_quota())
    with pytest.raises(ToolError, match="只有 PikPak API"):
        run(m.pikpak_offline_download(["magnet:?xt=urn:btih:abc"]))


def test_upload_file_and_folder(dav, tmp_path):
    (tmp_path / "a.txt").write_bytes(b"hello")
    album = tmp_path / "相簿"
    (album / "2024").mkdir(parents=True)
    (album / "2024" / "1.jpg").write_bytes(b"img1")
    (album / "2.jpg").write_bytes(b"img2")
    r = run(m.pikpak_upload([str(tmp_path / "a.txt"), str(album)], "/上傳"))
    assert r["uploaded"] == 3 and r["failed"] == 0
    assert dav.files["/上傳/a.txt"] == b"hello"
    assert dav.files["/上傳/相簿/2024/1.jpg"] == b"img1"
    r = run(m.pikpak_upload([str(tmp_path / "a.txt")], "/上傳"))
    assert r["skipped"] == 1 and r["uploaded"] == 0


def test_upload_needs_absolute_and_existing(dav, tmp_path):
    with pytest.raises(ToolError, match="完整路徑"):
        run(m.pikpak_upload(["relative.txt"], "/"))
    with pytest.raises(ToolError, match="本機找不到"):
        run(m.pikpak_upload([str(tmp_path / "nope.txt")], "/"))


def test_download_file_and_folder(dav, tmp_path):
    r = run(m.pikpak_download(["/電影/Dune.mp4", "/電影/續集"], str(tmp_path)))
    assert r["downloaded"] == 2 and r["via"] == "webdav"
    assert (tmp_path / "Dune.mp4").read_bytes() == b"B" * 10
    assert (tmp_path / "續集" / "3.mkv").read_bytes() == b"D" * 5
    assert not list(tmp_path.rglob("*.part"))
    r = run(m.pikpak_download(["/電影/Dune.mp4"], str(tmp_path)))
    assert r["skipped"] == 1


def test_upload_download_without_dav(drive, monkeypatch, tmp_path):
    monkeypatch.delenv("PIKPAK_WEBDAV_URL", raising=False)
    monkeypatch.setattr(m, "_dav", None)
    with pytest.raises(ToolError, match="PIKPAK_WEBDAV_URL"):
        run(m.pikpak_upload([str(tmp_path)], "/"))


def test_mount_commands_hide_password(dav):
    r = run(m.pikpak_mount("windows", "p"))
    assert r["drive"] == "P:" and "s3cret" not in str(r) and URL in r["command"]
    r = run(m.pikpak_mount("rclone"))
    assert "s3cret" not in str(r) and "vendor=other" in r["config_command"]
    with pytest.raises(ToolError, match="D 到 Z"):
        run(m.pikpak_mount("windows", "C"))


def test_mount_execute_masks_password(dav, monkeypatch):
    calls = []

    class R:
        returncode = 0
        stdout = "指令順利完成 s3cret".encode()
        stderr = b""

    def fake_run(args, **kw):
        calls.append(args)
        return R()

    monkeypatch.setattr(m.subprocess, "run", fake_run)
    monkeypatch.setattr(m.os, "name", "nt")
    r = run(m.pikpak_mount("windows", "Q", execute=True))
    assert calls[0][:3] == ["net", "use", "Q:"] and "s3cret" in calls[0]
    assert r["ok"] and "s3cret" not in str(r) and "***" in r["output"]


def test_stream_folder_and_playlist(dav, tmp_path):
    r = run(m.pikpak_stream("/電影"))
    assert [i["name"] for i in r["items"]] == ["Dune.mp4", "沙丘 2.mkv"]
    assert r["items"][1]["url"] == URL + "/%E9%9B%BB%E5%BD%B1/%E6%B2%99%E4%B8%98%202.mkv"
    assert "s3cret" not in str(r)
    r = run(m.pikpak_stream("/電影/沙丘 2.mkv", save_playlist=str(tmp_path / "list")))
    text = (tmp_path / "list.m3u").read_text(encoding="utf-8")
    assert "https://u:s3cret@dav.example.com/dav/" in text and "s3cret" not in str(r)
    with pytest.raises(ToolError, match="沒有影片"):
        run(m.pikpak_stream("/空的"))


def test_url_without_scheme_gets_https(monkeypatch):
    monkeypatch.setenv("PIKPAK_WEBDAV_URL", "dav.example.com")
    monkeypatch.setenv("PIKPAK_WEBDAV_USERNAME", "u")
    monkeypatch.setenv("PIKPAK_WEBDAV_PASSWORD", "p")
    assert m._dav_settings()[0] == "https://dav.example.com"