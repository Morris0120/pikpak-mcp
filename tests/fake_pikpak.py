"""測試用的假 PikPak：在記憶體裡模擬一個雲端硬碟，介面和 pikpakapi.PikPakApi 一致。"""
from __future__ import annotations

import itertools
from typing import Any

from pikpakapi import PikPakApi
from pikpakapi.PikpakException import PikpakException

_ids = itertools.count(1)


class FakePikPak:
    def __init__(self) -> None:
        self.files: dict[str, dict[str, Any]] = {}
        self.trashed: dict[str, dict[str, Any]] = {}
        self.starred: set[str] = set()
        self._path_id_cache: dict[str, Any] = {}
        self.calls: list[tuple] = []

    # ---- 建立測試資料 ----
    def add(self, path: str, size: int = 0, hash_: str | None = None, created: str = "2026-01-01T00:00:00Z", folder: bool = False) -> str:
        parts = [p for p in path.split("/") if p]
        parent = None
        for i, name in enumerate(parts):
            last = i == len(parts) - 1
            existing = next((f for f in self.files.values() if f["parent_id"] == parent and f["name"] == name), None)
            if existing and (not last or folder):
                parent = existing["id"]
                continue
            fid = f"id{next(_ids)}"
            is_folder = folder or not last
            self.files[fid] = {
                "id": fid, "name": name, "parent_id": parent,
                "kind": "drive#folder" if is_folder else "drive#file",
                "size": "0" if is_folder else str(size),
                "hash": None if is_folder else (hash_ or f"h-{fid}"),
                "created_time": created, "modified_time": created,
            }
            parent = fid
        return parent

    def path_of(self, fid: str) -> str:
        parts = []
        while fid:
            f = self.files[fid]
            parts.append(f["name"])
            fid = f["parent_id"]
        return "/" + "/".join(reversed(parts))

    def paths(self) -> set[str]:
        return {self.path_of(i) for i in self.files}

    # ---- PikPakApi 介面 ----
    async def file_list(self, size=100, parent_id=None, next_page_token=None, additional_filters=None):
        if parent_id == "*":
            items = [f for f in self.files.values() if f["id"] in self.starred]
        else:
            items = [f for f in self.files.values() if f["parent_id"] == parent_id]
        items = sorted(items, key=lambda f: f["name"])
        start = int(next_page_token or 0)
        page = items[start : start + size]
        nxt = str(start + size) if start + size < len(items) else ""
        return {"files": [dict(f) for f in page], "next_page_token": nxt}

    async def path_to_id(self, path, create=False):
        return await PikPakApi.path_to_id(self, path, create)

    async def create_folder(self, name="新建文件夹", parent_id=None):
        self.calls.append(("create_folder", name))
        fid = f"id{next(_ids)}"
        self.files[fid] = {"id": fid, "name": name, "parent_id": parent_id, "kind": "drive#folder", "size": "0",
                           "created_time": "2026-12-22T00:00:00Z", "modified_time": "2026-12-22T00:00:00Z"}
        return {"file": dict(self.files[fid])}

    def _check(self, ids):
        for i in ids:
            if i not in self.files:
                raise PikpakException(f"file not found: {i}")

    async def file_batch_move(self, ids, to_parent_id=None):
        assert len(ids) <= 100
        self._check(ids)
        self.calls.append(("move", list(ids), to_parent_id))
        for i in ids:
            self.files[i]["parent_id"] = to_parent_id
        return {}

    async def file_batch_copy(self, ids, to_parent_id=None):
        self._check(ids)
        self.calls.append(("copy", list(ids), to_parent_id))
        for i in ids:
            nid = f"id{next(_ids)}"
            self.files[nid] = {**self.files[i], "id": nid, "parent_id": to_parent_id}
        return {}

    async def file_rename(self, id, new_file_name):
        self._check([id])
        self.calls.append(("rename", id, new_file_name))
        self.files[id]["name"] = new_file_name
        return {"file": dict(self.files[id])}

    async def delete_to_trash(self, ids):
        assert len(ids) <= 100
        self._check(ids)
        self.calls.append(("trash", list(ids)))
        def drop(fid):  # 資料夾進垃圾桶時，裡面的東西一起走
            for child in [c for c, f in self.files.items() if f["parent_id"] == fid]:
                drop(child)
            self.trashed[fid] = self.files.pop(fid)

        for i in ids:
            drop(i)
        return {}

    async def untrash(self, ids):
        for i in ids:
            self.files[i] = self.trashed.pop(i)
        return {}

    async def offline_download(self, file_url, parent_id=None, name=None):
        if not file_url.startswith(("magnet:", "http", "ed2k", "thunder")):
            raise PikpakException("invalid url")
        self.calls.append(("offline", file_url, parent_id, name))
        return {"task": {"id": f"t{next(_ids)}", "file_id": "f", "file_name": name or "dl", "phase": "PHASE_TYPE_RUNNING"}}

    async def offline_list(self, size=10000, next_page_token=None, phase=None):
        tasks = [
            {"id": "t1", "file_name": "a.mkv", "phase": "PHASE_TYPE_RUNNING", "progress": 40, "file_size": "1000"},
            {"id": "t2", "file_name": "b.mkv", "phase": "PHASE_TYPE_ERROR", "message": "no seeds"},
            {"id": "t3", "file_name": "c.mkv", "phase": "PHASE_TYPE_COMPLETE", "progress": 100},
        ]
        return {"tasks": [t for t in tasks if t["phase"] in (phase or [])]}

    async def offline_task_retry(self, task_id):
        if task_id == "bad":
            raise PikpakException("task not found")
        return {}

    async def get_download_url(self, file_id):
        f = self.files[file_id]
        return {**f, "web_content_link": f"https://dl/{file_id}", "medias": [{"media_name": "1080P", "link": {"url": f"https://st/{file_id}"}}]}

    async def offline_file_info(self, file_id):
        self._check([file_id])
        return dict(self.files[file_id])

    async def events(self, size=100, next_page_token=None):
        return {"events": [{"type": "TYPE_UPLOAD", "file_name": "x.pdf", "file_id": "id1", "created_time": "2026-12-21"}]}

    async def get_quota_info(self):
        return {"quota": {"limit": str(10 * 1024**4), "usage": str(6 * 1024**4), "usage_in_trash": "0"}}

    async def vip_info(self):
        return {"data": {"status": "ok", "type": "platinum"}}

    async def get_transfer_quota(self):
        return {"base": {}}

    async def file_batch_star(self, ids):
        self.starred.update(ids)
        return {}

    async def file_batch_unstar(self, ids):
        self.starred.difference_update(ids)
        return {}

    async def file_star_list(self, size=100, next_page_token=None):
        return await self.file_list(size=size, parent_id="*")

    async def file_batch_share(self, ids, need_password=False, expiration_days=-1):
        return {"share_id": "S1", "share_url": "https://mypikpak.com/s/S1", "pass_code": "ab12" if need_password else ""}

    async def get_share_info(self, share_link, pass_code=None):
        if "bad" in share_link:
            return ValueError("Share Link Is Not Right")
        if "locked" in share_link and not pass_code:
            return {"share_status": "PASS_CODE_EMPTY", "share_status_text": "需要提取碼"}
        return {"share_status": "OK", "pass_code_token": "tok", "title": "分享",
                "files": [{"id": "s1", "name": "A.mkv", "kind": "drive#file", "size": "100"},
                          {"id": "s2", "name": "B.mkv", "kind": "drive#file", "size": "200"}]}

    async def restore(self, share_id, pass_code_token, file_ids):
        self.calls.append(("restore", share_id, pass_code_token, list(file_ids)))
        return {"restore_status": "RESTORE_COMPLETE", "restore_task_id": "rt1"}
