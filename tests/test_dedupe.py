"""v1.3：整個資料夾重複、保留規則、分批掃描。"""
from conftest import run

import pikpak_mcp as m

GB = 1024**3


def copies(drive, base, created_list, files=(("a.mp4", 3 * GB, "HA"), ("sub/b.mp4", 1 * GB, "HB"))):
    for name, created in zip(base, created_list):
        for rel, size, h in files:
            drive.add(f"{name}/{rel}", size, h, created)


def test_identical_folders_reported_once_keep_original_name(drive):
    # 三份同一批存進來（時間差毫秒），應保留沒有 (1)(2) 的原版
    copies(drive, ["/X/pack(2)", "/X/pack(1)", "/X/pack"],
           ["2026-06-09T14:03:27.400Z", "2026-06-09T14:03:27.401Z", "2026-06-09T14:03:27.402Z"])
    r = run(m.pikpak_find_duplicates("/"))
    assert r["duplicate_folders_found"] == 1
    g = r["duplicate_folders"][0]
    assert g["keep"]["path"] == "/X/pack"
    assert {d["path"] for d in g["duplicates"]} == {"/X/pack(1)", "/X/pack(2)"}
    assert g["files_each"] == 2 and g["size_each"] == "4.00 GB"
    assert r["folders_reclaimable"] == "8.00 GB"
    # 子資料夾 sub 不另外列，檔案也不再重複列
    assert r["groups_found"] == 0
    assert r["total_reclaimable"] == "8.00 GB"
    assert set(r["duplicate_ids_shown"]) == {d["id"] for d in g["duplicates"]}


def test_earliest_wins_when_clearly_older(drive):
    copies(drive, ["/old(1)", "/new"], ["2026-01-01T00:00:00Z", "2026-05-01T00:00:00Z"])
    r = run(m.pikpak_find_duplicates("/"))
    assert r["duplicate_folders"][0]["keep"]["path"] == "/old(1)"


def test_file_keep_rule_same_batch_prefers_clean_name(drive):
    drive.add("/v/movie (1).mkv", GB, "H1", "2026-06-01T00:00:00Z")
    drive.add("/v/movie.mkv", GB, "H1", "2026-06-01T00:00:02Z")
    drive.add("/w/other.mkv", 10, "H9")
    r = run(m.pikpak_find_duplicates("/"))
    assert r["groups"][0]["keep"]["path"] == "/v/movie.mkv"


def test_same_hash_different_size_not_duplicate(drive):
    drive.add("/a/x.mkv", 100, "SAME")
    drive.add("/b/x.mkv", 200, "SAME")
    r = run(m.pikpak_find_duplicates("/"))
    assert r["groups_found"] == 0


def test_partial_overlap_is_not_folder_duplicate(drive):
    drive.add("/A/1.mp4", GB, "H1")
    drive.add("/A/2.mp4", GB, "H2")
    drive.add("/B/1.mp4", GB, "H1")
    r = run(m.pikpak_find_duplicates("/"))
    assert r["duplicate_folders_found"] == 0
    assert r["groups_found"] == 1


def test_only_child_folder_not_paired_with_parent(drive):
    # /P 只包含 /P/Q，兩者內容相同，但不是副本
    drive.add("/P/Q/1.mp4", GB, "H1")
    r = run(m.pikpak_find_duplicates("/"))
    assert r["duplicate_folders_found"] == 0


def test_nested_duplicate_elsewhere_still_found(drive):
    copies(drive, ["/P1", "/P2"], ["2026-01-01T00:00:00Z", "2026-02-01T00:00:00Z"])
    drive.add("/Z/copy-of-sub/b.mp4", GB, "HB", "2026-03-01T00:00:00Z")
    r = run(m.pikpak_find_duplicates("/"))
    paths = [(g["keep"]["path"], [d["path"] for d in g["duplicates"]]) for g in r["duplicate_folders"]]
    assert ("/P1", ["/P2"]) in paths
    assert ("/P1/sub", ["/Z/copy-of-sub"]) in paths


def test_scan_resumes_in_batches(drive, monkeypatch):
    for i in range(6):
        drive.add(f"/d{i}/f.mp4", GB, f"H{i}")
    drive.add("/d5/g.mp4", GB, "H0")
    monkeypatch.setattr(m, "MAX_FOLDERS_PER_SCAN", 3)
    m._scans.clear()
    r1 = run(m.pikpak_find_duplicates("/"))
    assert r1["truncated"] and r1["scan_progress"]["folders_waiting"] > 0
    r = r1
    for _ in range(5):
        if not r["truncated"]:
            break
        r = run(m.pikpak_find_duplicates("/"))
    assert not r["truncated"] and r["folders_scanned"] == 7
    assert r["groups_found"] == 1 and r["groups"][0]["keep"]["path"] == "/d0/f.mp4"
    assert not m._scans  # 掃完就清掉


def test_small_drive_single_pass(drive):
    drive.add("/a/x.mp4", 10)
    m._scans.clear()
    r = run(m.pikpak_folder_overview("/"))
    assert not r["truncated"] and "scan_progress" not in r and not m._scans


def test_changes_reset_partial_scan(drive, monkeypatch):
    for i in range(5):
        drive.add(f"/d{i}/f.mp4", 1)
    monkeypatch.setattr(m, "MAX_FOLDERS_PER_SCAN", 2)
    m._scans.clear()
    run(m.pikpak_folder_overview("/"))
    assert m._scans
    run(m.pikpak_create_folder("/new"))
    run(m.pikpak_move(["/d0/f.mp4"], "/new"))
    assert not m._scans
