import json
import sys

import pytest
from conftest import run
from mcp.server.mcpserver.exceptions import ToolError

import pikpak_mcp as m

GB = 1024**3


def seed(d):
    d.add("/下載/【高清影视之家发布 www.HDBTHD.com】沙丘2.2024.1080p.mkv", 5 * GB, "H1", "2026-03-01T00:00:00Z")
    d.add("/下載/沙丘2.zh.srt", 50_000, "H2")
    d.add("/下載/講義.pdf", 2_000_000, "H3")
    d.add("/下載/photo.JPG", 3_000_000, "H4")
    d.add("/下載/setup.exe", 80_000_000, "H5")
    d.add("/下載/random.xyz123", 10, "H6")
    d.add("/下載/舊的/沙丘2 copy.mkv", 5 * GB, "H1", "2026-05-01T00:00:00Z")
    d.add("/下載/舊的/空的/更空", folder=True)
    d.add("/下載/影片/已整理.mp4", GB, "H7")
    d.add("/電影/Dune.mkv", 4 * GB, "H8")
    d.add("/空資料夾", folder=True)


# ---- 瀏覽 ----

def test_list_sort_and_filter(drive):
    seed(drive)
    r = run(m.pikpak_list("/下載"))
    assert [i["type"] for i in r["items"]][:2] == ["folder", "folder"]
    r = run(m.pikpak_list("/下載", sort_by="size", only="files"))
    assert r["items"][0]["name"].endswith("1080p.mkv") and all(i["type"] == "file" for i in r["items"])
    assert r["items"][0]["category"] == "影片"


def test_list_missing_path_is_clear_error(drive):
    seed(drive)
    with pytest.raises(ToolError, match="找不到路徑：/下載/不存在"):
        run(m.pikpak_list("/下載/不存在"))


def test_missing_credentials(monkeypatch):
    monkeypatch.delenv("PIKPAK_USERNAME", raising=False)
    monkeypatch.delenv("PIKPAK_TOKEN", raising=False)
    monkeypatch.setattr(m, "_client", None)
    with pytest.raises(ToolError, match="PIKPAK_USERNAME"):
        run(m.pikpak_quota())


def test_search_multiword_and_category(drive):
    seed(drive)
    r = run(m.pikpak_search("沙丘2 mkv"))
    assert r["count"] == 2
    assert {i["path"] for i in r["items"]} == {
        "/下載/【高清影视之家发布 www.HDBTHD.com】沙丘2.2024.1080p.mkv", "/下載/舊的/沙丘2 copy.mkv"}
    r = run(m.pikpak_search("", category="字幕"))
    assert [i["name"] for i in r["items"]] == ["沙丘2.zh.srt"]
    r = run(m.pikpak_search("", category="資料夾", path="/下載"))
    assert {i["name"] for i in r["items"]} >= {"舊的", "空的", "影片"}


def test_file_info(drive):
    seed(drive)
    r = run(m.pikpak_file_info("/電影/Dune.mkv"))
    assert r["hash"] == "H8" and r["size"] == "4.00 GB" and r["path"] == "/電影/Dune.mkv"


def test_overview(drive):
    seed(drive)
    r = run(m.pikpak_folder_overview("/下載"))
    assert r["files"] == 8
    assert r["by_category"][0]["category"] == "影片"
    assert r["largest_files"][0]["size"] == "5.00 GB"
    assert r["largest_subfolders"][0]["name"] == "舊的"
    assert r["empty_folders"] == 1  # 只報 /下載/舊的/空的，不重複報 更空
    assert r["files_in_root_level"] == 6


def test_largest_files(drive):
    seed(drive)
    r = run(m.pikpak_largest_files("/", top=3, min_size_mb=100))
    assert r["count_matching"] == 4 and len(r["items"]) == 3


def test_duplicates_by_content(drive):
    seed(drive)
    r = run(m.pikpak_find_duplicates("/"))
    assert r["groups_found"] == 1
    g = r["groups"][0]
    assert g["keep"]["path"].endswith("1080p.mkv")  # 較早上傳的保留
    assert g["duplicates"][0]["path"] == "/下載/舊的/沙丘2 copy.mkv"
    assert r["total_reclaimable"] == "5.00 GB"
    assert r["duplicate_ids_shown"] == [g["duplicates"][0]["id"]]


def test_duplicates_by_name(drive):
    drive.add("/a/x.pdf", 10)
    drive.add("/b/X.pdf", 20)
    assert run(m.pikpak_find_duplicates("/", by="name"))["groups_found"] == 1
    assert run(m.pikpak_find_duplicates("/", by="name_and_size"))["groups_found"] == 0


def test_quota_recent_starred(drive):
    seed(drive)
    q = run(m.pikpak_quota())
    assert q["percent_used"] == 60.0 and q["free"] == "4.00 TB"
    assert run(m.pikpak_recent())["count"] == 1
    run(m.pikpak_star(["/電影/Dune.mkv"]))
    assert [i["name"] for i in run(m.pikpak_starred())["items"]] == ["Dune.mkv"]
    run(m.pikpak_star(["/電影/Dune.mkv"], unstar=True))
    assert run(m.pikpak_starred())["count"] == 0


def test_download_link(drive):
    seed(drive)
    r = run(m.pikpak_download_link("/電影/Dune.mkv"))
    assert r["download_url"].startswith("https://dl/") and r["stream_urls"][0]["quality"] == "1080P"
    with pytest.raises(ToolError, match="資料夾"):
        run(m.pikpak_download_link("/電影"))


# ---- 離線下載 ----

def test_offline_batch_and_errors(drive):
    seed(drive)
    r = run(m.pikpak_offline_download(["magnet:?xt=urn:btih:a\nmagnet:?xt=urn:btih:b", "not-a-link"], folder="/下載/新番"))
    assert r["added"] == 2 and r["failed"] == 1
    assert "/下載/新番" in drive.paths()
    assert run(m.pikpak_offline_tasks())["by_phase"] == {"running": 1, "error": 1}
    assert run(m.pikpak_offline_tasks("all"))["count"] == 3
    rr = run(m.pikpak_retry_task(["t2", "bad"]))
    assert rr["retried"] == 1


# ---- 檔案操作 ----

def test_move_copy_rename_trash_restore(drive):
    seed(drive)
    run(m.pikpak_create_folder("/課程/熱力學"))
    run(m.pikpak_move(["/下載/講義.pdf"], "/課程/熱力學"))
    assert "/課程/熱力學/講義.pdf" in drive.paths()
    run(m.pikpak_copy(["/課程/熱力學/講義.pdf"], "/備份"))
    assert "/備份/講義.pdf" in drive.paths()
    run(m.pikpak_rename("/備份/講義.pdf", "熱力學講義.pdf"))
    assert "/備份/熱力學講義.pdf" in drive.paths()
    t = run(m.pikpak_trash(["/備份/熱力學講義.pdf"]))
    assert "/備份/熱力學講義.pdf" not in drive.paths()
    run(m.pikpak_restore(t["ids"]))
    assert "/備份/熱力學講義.pdf" in drive.paths()
    with pytest.raises(ToolError, match="根目錄"):
        run(m.pikpak_trash(["/"]))
    with pytest.raises(ToolError):
        run(m.pikpak_rename("/備份", "a/b"))


def test_batch_ops_are_chunked(drive):
    for i in range(250):
        drive.add(f"/many/f{i}.txt", 1)
    ids = [f["id"] for f in drive.files.values() if f["name"].startswith("f")]
    run(m.pikpak_move(ids, "/dest"))
    moves = [c for c in drive.calls if c[0] == "move"]
    assert [len(c[1]) for c in moves] == [100, 100, 50]


# ---- 分享 ----

def test_share_and_save(drive):
    seed(drive)
    s = run(m.pikpak_share(["/電影/Dune.mkv"], with_password=True, expiration_days=7))
    assert s["pass_code"] == "ab12" and s["expires"] == "7 天"
    p = run(m.pikpak_share_preview("https://mypikpak.com/s/ABC"))
    assert p["count"] == 2 and p["total_size"] == "300 B"
    r = run(m.pikpak_save_share("https://mypikpak.com/s/ABC", file_ids=["s2"]))
    assert r["names"] == ["B.mkv"] and drive.calls[-1] == ("restore", "ABC", "tok", ["s2"])
    with pytest.raises(ToolError, match="提取碼"):
        run(m.pikpak_share_preview("https://mypikpak.com/s/locked"))
    with pytest.raises(ToolError, match="看不懂"):
        run(m.pikpak_share_preview("https://example.com/xyz"))


# ---- 整理 ----

def test_organize_preview_then_apply(drive):
    seed(drive)
    before = drive.paths()
    p = run(m.pikpak_organize("/下載"))
    assert p["mode"] == "preview" and drive.paths() == before  # 預覽不動任何東西
    assert p["folders_to_use"] == {"/下載/影片": 1, "/下載/字幕": 1, "/下載/文件": 1, "/下載/圖片": 1, "/下載/安裝檔": 1, "/下載/其他": 1} or set(p["folders_to_use"]) == {
        "/下載/影片", "/下載/字幕", "/下載/文件", "/下載/圖片", "/下載/安裝檔", "/下載/其他"}
    a = run(m.pikpak_organize("/下載", plan_id=p["plan_id"]))
    assert a["mode"] == "applied" and a["moved"] == 6 and not a["errors"]
    paths = drive.paths()
    assert "/下載/文件/講義.pdf" in paths and "/下載/圖片/photo.JPG" in paths
    assert "/下載/影片/已整理.mp4" in paths  # 原本在影片資料夾的沒被動到
    # 再預覽一次應該沒事可做
    assert run(m.pikpak_organize("/下載"))["files_to_move"] == 0


def test_organize_stale_plan_is_refused(drive):
    seed(drive)
    p = run(m.pikpak_organize("/下載"))
    drive.add("/下載/new.pdf", 5)
    r = run(m.pikpak_organize("/下載", plan_id=p["plan_id"]))
    assert r["mode"] == "preview" and "warning" in r
    assert not any(c[0] == "move" for c in drive.calls)


def test_organize_name_collision_and_filters(drive):
    drive.add("/in/a.pdf", 1)
    drive.add("/in/文件/a.pdf", 1)
    drive.add("/in/b.mkv", 1)
    p = run(m.pikpak_organize("/in", only_categories=["文件"]))
    assert p["files_to_move"] == 0 and p["skipped"][0]["path"] == "/in/a.pdf"
    p = run(m.pikpak_organize("/in", by="extension"))
    assert set(p["folders_to_use"]) == {"/in/PDF", "/in/MKV"}


def test_organize_by_month_with_subfolders_and_target(drive):
    seed(drive)
    p = run(m.pikpak_organize("/下載", by="month", include_subfolders=True, target_root="/歸檔"))
    assert "/歸檔/2026-03" in p["folders_to_use"] and "/歸檔/2026-05" in p["folders_to_use"]
    run(m.pikpak_organize("/下載", by="month", include_subfolders=True, target_root="/歸檔", plan_id=p["plan_id"]))
    assert "/歸檔/2026-05/沙丘2 copy.mkv" in drive.paths()


def test_organize_requires_path(drive):
    with pytest.raises(ToolError, match="/ 開頭"):
        run(m.pikpak_organize("id123"))


def test_batch_rename_clean(drive):
    seed(drive)
    p = run(m.pikpak_batch_rename("/下載"))
    assert p["files_to_rename"] == 1 and p["renames"][0]["new"] == "沙丘2.2024.1080p.mkv"
    run(m.pikpak_batch_rename("/下載", plan_id=p["plan_id"]))
    assert "/下載/沙丘2.2024.1080p.mkv" in drive.paths()


def test_batch_rename_template_and_collisions(drive):
    for n in ["ep10.mkv", "ep2.mkv", "ep1.mkv", "notes.txt"]:
        drive.add(f"/s/{n}", 1)
    p = run(m.pikpak_batch_rename("/s", mode="template", template="S01E{n}{ext}", name_contains="ep"))
    assert [(r["old"], r["new"]) for r in p["renames"]] == [
        ("ep1.mkv", "S01E01.mkv"), ("ep2.mkv", "S01E02.mkv"), ("ep10.mkv", "S01E03.mkv")]
    p = run(m.pikpak_batch_rename("/s", mode="replace", find="ep", replace_with="notes"))
    assert p["files_to_rename"] == 3  # notes.txt 是不同副檔名，不衝突
    p = run(m.pikpak_batch_rename("/s", mode="regex", find=r"^ep(\d+)$", replace_with=r"notes"))
    assert p["files_to_rename"] == 1 and len(p["skipped"]) == 2  # 三個都想叫 notes.mkv
    with pytest.raises(ToolError, match="正規表示式"):
        run(m.pikpak_batch_rename("/s", mode="regex", find="("))
    with pytest.raises(ToolError, match="template"):
        run(m.pikpak_batch_rename("/s", mode="template", template="{bad}"))


def test_remove_empty_folders(drive):
    seed(drive)
    p = run(m.pikpak_remove_empty_folders("/"))
    assert set(p["folders"]) == {"/下載/舊的/空的", "/空資料夾"}
    run(m.pikpak_remove_empty_folders("/", plan_id=p["plan_id"]))
    paths = drive.paths()
    assert "/空資料夾" not in paths and "/下載/舊的/空的/更空" not in paths
    assert "/下載/舊的/沙丘2 copy.mkv" in paths


def test_empty_folder_beyond_depth_not_reported(drive):
    drive.add("/a/b/c/d/file.txt", 1)
    p = run(m.pikpak_remove_empty_folders("/", max_depth=2))
    assert p["empty_folders"] == 0  # 沒掃到底的不能當成空的


# ---- 檔名清理 ----

@pytest.mark.parametrize("src,expected", [
    ("【高清影视之家发布 www.HDBTHD.com】沙丘2.Dune.2024.1080p.mkv", "沙丘2.Dune.2024.1080p.mkv"),
    ("[电影天堂www.dytt89.com]奧本海默.BD.1080p.mp4", "奧本海默.BD.1080p.mp4"),
    ("www.ygdy8.com.流浪地球2.mp4", "流浪地球2.mp4"),
    ("電影.BD1080p.ygdy8.com.mp4", "電影.BD1080p.mp4"),
    ("@某某公众号 期末考古題.zip", "期末考古題.zip"),
    ("report.final..v2.docx", "report.final.v2.docx"),
    ("[SubsPlease] Frieren - 01 (1080p).mkv", "[SubsPlease] Frieren - 01 (1080p).mkv"),
    ("Inception (2010) [1080p].mkv", "Inception (2010) [1080p].mkv"),
    ("The.Office.in.mkv", "The.Office.in.mkv"),
    ("Dr.Who.tv.mkv", "Dr.Who.tv.mkv"),
    ("【www.xx.com】", "【www.xx.com】"),  # 清完會變空的就保留原名
])
def test_clean_name(src, expected):
    assert m.clean_name(src) == expected


def test_session_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(m, "SESSION_FILE", tmp_path / "s.json")

    class C:
        username, encoded_token, device_id, user_id, password = "me@x.com", "TOK", "DEV", "U1", "secret"

    m._save_session(C())
    data = json.loads((tmp_path / "s.json").read_text())
    assert "password" not in data and "secret" not in json.dumps(data)
    assert m._load_session("me@x.com")["encoded_token"] == "TOK"
    assert m._load_session("other@x.com") is None
