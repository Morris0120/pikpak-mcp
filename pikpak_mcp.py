# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "mcp>=2,<3",
#     "pikpakapi>=0.1.11",
# ]
# ///
"""PikPak MCP server.

讓 Claude（或其他支援 MCP 的用戶端）操作你的 PikPak 雲端硬碟：
瀏覽、搜尋、離線下載、取得下載連結、整理檔案（依類型歸檔、批次改名、
清除檔名廣告、找重複檔、找空資料夾）、分享與轉存分享連結。

使用非官方的 PikPakAPI（https://github.com/Quan666/PikPakAPI），
PikPak 改版時可能失效。
"""

from __future__ import annotations

import asyncio
import base64
import email.utils
import functools
import hashlib
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

import httpx  # mcp 已經依賴 httpx
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pikpakapi import PikPakApi
from pikpakapi.PikpakException import PikpakException

__version__ = "1.3.0"

# stdio 傳輸用 stdout 交換訊息，日誌一律寫到 stderr
logging.basicConfig(stream=sys.stderr, level=os.environ.get("PIKPAK_LOG_LEVEL", "WARNING"))
log = logging.getLogger("pikpak-mcp")

SESSION_FILE = Path(
    os.environ.get("PIKPAK_SESSION_FILE", Path.home() / ".pikpak-mcp" / "session.json")
).expanduser()
# 每掃一個資料夾之間的間隔（秒），避免請求太密集被 PikPak 限流
THROTTLE = float(os.environ.get("PIKPAK_THROTTLE", "0.15"))
MAX_FOLDERS_PER_SCAN = int(os.environ.get("PIKPAK_MAX_FOLDERS", "1500"))  # 每次呼叫最多掃幾個資料夾
BATCH = 100  # 批次搬移／刪除每次最多幾個 id

mcp = MCPServer(
    name="pikpak",
    version=__version__,
    instructions=(
        "Tools for the user's PikPak cloud drive. Paths start with '/' (e.g. '/Movies/2024'); "
        "anything not starting with '/' is treated as a PikPak file id.\n"
        "Organizing tools (pikpak_organize, pikpak_batch_rename, pikpak_remove_empty_folders) "
        "work in two steps: call without plan_id to get a preview and a plan_id, show the user the "
        "preview, and only after they agree call again with that plan_id to apply it.\n"
        "Never trash files or create share links without the user's explicit confirmation in chat. "
        "Start a cleanup with pikpak_folder_overview to see what is there.\n"
        "If a tool reports a login or setup problem, call pikpak_status and relay its next_steps to the user.\n"
        "WebDAV tools: pikpak_upload / pikpak_download move files between this computer and PikPak "
        "(local paths must be absolute); pikpak_mount maps PikPak as a drive; pikpak_stream gives player URLs. "
        "Ask before pikpak_mount with execute=true. If only WebDAV is configured, listing, renaming, moving and "
        "copying still work but API-only tools (quota, offline download, share, search) report that they need PIKPAK_TOKEN or the main account."
    ),
)

# ---------------------------------------------------------------------------
# 登入與 session 快取
# ---------------------------------------------------------------------------

_client: PikPakApi | None = None
_client_lock = asyncio.Lock()


def _save_session(client: PikPakApi) -> None:
    """只存 token 與 device_id，不存密碼。"""
    try:
        SESSION_FILE.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "username": client.username,
            "encoded_token": client.encoded_token,
            "device_id": client.device_id,
            "user_id": client.user_id,
        }
        SESSION_FILE.write_text(json.dumps(data), encoding="utf-8")
        try:
            os.chmod(SESSION_FILE, 0o600)
        except OSError:
            pass
    except OSError as e:
        log.warning("無法寫入 session 檔：%s", e)


async def _on_token_refresh(client: PikPakApi, **_: Any) -> None:
    _save_session(client)


def _load_session(username: str) -> dict[str, Any] | None:
    try:
        data = json.loads(SESSION_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if data.get("username") != username or not data.get("encoded_token"):
        return None
    return data


def _new_client(username: str, password: str, session: dict[str, Any] | None) -> PikPakApi:
    kwargs: dict[str, Any] = {
        "username": username,
        "password": password,
        "token_refresh_callback": _on_token_refresh,
    }
    proxy = os.environ.get("PIKPAK_PROXY")
    kwargs["httpx_client_args"] = {"timeout": 30, **({"proxy": proxy} if proxy else {})}
    if session:
        kwargs["encoded_token"] = session["encoded_token"]
        if session.get("device_id"):
            kwargs["device_id"] = session["device_id"]
    client = PikPakApi(**kwargs)
    if session and session.get("user_id"):
        client.user_id = session["user_id"]
    return client


def _jwt_claims(token: str) -> dict[str, Any]:
    """讀 JWT 的 payload（不驗簽，只拿 sub / exp / scope 來顯示和檢查）。"""
    try:
        part = token.split(".")[1]
        part += "=" * (-len(part) % 4)
        return json.loads(base64.urlsafe_b64decode(part))
    except (IndexError, ValueError):
        return {}


def _token_expiry(claims: dict[str, Any]) -> str | None:
    exp = claims.get("exp")
    if not isinstance(exp, (int, float)):
        return None
    return datetime.fromtimestamp(exp, timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M")


class TokenPikPakApi(PikPakApi):
    """用 PikPak 網頁「個人訪問令牌」登入：不需要帳號密碼，Google／Apple 登入的帳號也能用。"""

    def __init__(self, token: str, httpx_client_args: dict[str, Any] | None = None) -> None:
        fake = base64.b64encode(json.dumps({"access_token": token, "refresh_token": "-"}).encode()).decode()
        super().__init__(
            encoded_token=fake,
            device_id=hashlib.md5(token.encode()).hexdigest(),
            httpx_client_args=httpx_client_args,
            request_max_retries=2,
            request_initial_backoff=1.0,
        )
        self.claims = _jwt_claims(token)
        self.user_id = self.claims.get("sub")

    async def refresh_access_token(self) -> None:
        # 個人訪問令牌不能刷新；PikPak 回 401 時直接講清楚
        raise PikpakException(
            "PikPak 拒絕了個人訪問令牌（可能已過期、被撤銷，或權限不足）。"
            "請到 PikPak 網頁「已連接應用 → 個人訪問令牌」重新建立，並更新 PIKPAK_TOKEN。"
        )

    async def captcha_init(self, action: str, meta: dict | None = None) -> dict[str, Any]:
        # 取得下載連結前要的 captcha token；令牌模式拿不到也照樣試著呼叫
        try:
            return await super().captcha_init(action, meta)
        except Exception as e:  # noqa: BLE001
            log.info("captcha_init 失敗，改不帶 captcha：%s", e)
            return {}


def _token_setting() -> str:
    return os.environ.get("PIKPAK_TOKEN", "").strip()


def _new_token_client(token: str) -> TokenPikPakApi:
    claims = _jwt_claims(token)
    if not claims:
        raise RuntimeError("PIKPAK_TOKEN 的格式不對：請貼上 PikPak 網頁產生的完整個人訪問令牌（三段用 . 分隔的長字串）。")
    exp = claims.get("exp")
    if isinstance(exp, (int, float)) and exp < datetime.now(timezone.utc).timestamp():
        raise RuntimeError(f"PIKPAK_TOKEN 已在 {_token_expiry(claims)} 過期，請到 PikPak 網頁重新建立個人訪問令牌。")
    proxy = os.environ.get("PIKPAK_PROXY")
    return TokenPikPakApi(token, {"timeout": 30, **({"proxy": proxy} if proxy else {})})


async def get_client() -> PikPakApi:
    """取得已登入的 client。順序：個人訪問令牌 → 快取 token → 帳號密碼。"""
    global _client
    async with _client_lock:
        if _client is not None:
            return _client

        token = _token_setting()
        if token:
            _client = _new_token_client(token)
            return _client

        username = os.environ.get("PIKPAK_USERNAME", "").strip()
        password = os.environ.get("PIKPAK_PASSWORD", "")
        if not username or not password:
            if _dav_settings() is not None:
                raise _need_api("這個功能")
            raise RuntimeError(
                "尚未設定登入方式。請在 MCP 設定檔的 env 填入 PIKPAK_TOKEN（PikPak 網頁的個人訪問令牌，推薦，"
                "Google 登入也能用），或 PIKPAK_USERNAME / PIKPAK_PASSWORD；"
                "也可以只填 PIKPAK_WEBDAV_URL / PIKPAK_WEBDAV_USERNAME / PIKPAK_WEBDAV_PASSWORD 使用 WebDAV 模式。"
            )

        session = _load_session(username)
        if session:
            client = _new_client(username, password, session)
            try:
                await client.refresh_access_token()  # 驗證 token 還能用，同時換新
                _client = client
                return _client
            except Exception as e:  # token 過期或失效 → 改用帳密登入
                log.info("快取 token 失效，改用帳密登入：%s", e)

        client = _new_client(username, password, None)
        await client.login()
        _save_session(client)
        _client = client
        return _client


# ---------------------------------------------------------------------------
# WebDAV（PikPak App 裡的 WebDAV 帳密；不需要主帳號密碼）
# ---------------------------------------------------------------------------

DAV_NS = "{DAV:}"
_PROPFIND_BODY = (
    '<?xml version="1.0" encoding="utf-8"?>'
    '<d:propfind xmlns:d="DAV:"><d:prop>'
    "<d:resourcetype/><d:getcontentlength/><d:getlastmodified/><d:getcontenttype/><d:creationdate/>"
    "</d:prop></d:propfind>"
)
CHUNK = 1024 * 1024


def _password_configured() -> bool:
    return bool(os.environ.get("PIKPAK_USERNAME", "").strip() and os.environ.get("PIKPAK_PASSWORD", ""))


def _api_configured() -> bool:
    return bool(_token_setting()) or _password_configured()


def _dav_settings() -> tuple[str, str, str] | None:
    """回傳 (網址, 帳號, 密碼)；沒設定完整就回傳 None。"""
    url = os.environ.get("PIKPAK_WEBDAV_URL", "").strip()
    user = (os.environ.get("PIKPAK_WEBDAV_USERNAME") or os.environ.get("PIKPAK_USERNAME") or "").strip()
    pw = os.environ.get("PIKPAK_WEBDAV_PASSWORD", "")
    if url and "://" not in url:
        url = "https://" + url  # App 上常只顯示 dav.xxx.com
    if url and user and pw:
        return url.rstrip("/"), user, pw
    return None


def _use_dav() -> bool:
    """瀏覽／搬移／改名這類兩邊都能做的操作：沒有主帳號、但有 WebDAV 時改走 WebDAV。"""
    return not _api_configured() and _dav_settings() is not None


def _need_api(what: str) -> RuntimeError:
    return RuntimeError(
        f"{what}只有 PikPak API 做得到，WebDAV 不支援。請在 MCP 設定檔的 env 填入 "
        "PIKPAK_TOKEN（PikPak 網頁「已連接應用 → 個人訪問令牌」，Google 登入也能用）"
        "或 PIKPAK_USERNAME / PIKPAK_PASSWORD 才能使用。"
    )


def _dav_missing() -> RuntimeError:
    return RuntimeError(
        "這個功能需要 WebDAV。請在 MCP 設定檔的 env 填入 PIKPAK_WEBDAV_URL（PikPak App 的 WebDAV 頁面上的伺服器網址）、"
        "PIKPAK_WEBDAV_USERNAME、PIKPAK_WEBDAV_PASSWORD（WebDAV 頁面上的帳號與密碼）。"
    )


class DavError(RuntimeError):
    pass


class Dav:
    """最小的 WebDAV 用戶端。路徑一律是 PikPak 裡的 '/a/b' 形式。"""

    def __init__(self, url: str, user: str, password: str, transport: Any = None) -> None:
        import httpx  # mcp 已經依賴 httpx

        self.base = url.rstrip("/")
        self.base_path = urllib.parse.urlsplit(self.base).path.rstrip("/")
        self.user = user
        proxy = os.environ.get("PIKPAK_PROXY")
        kwargs: dict[str, Any] = {"auth": (user, password), "timeout": httpx.Timeout(60, read=300), "follow_redirects": True}
        if transport is not None:
            kwargs["transport"] = transport
        elif proxy:
            kwargs["proxy"] = proxy
        self.http = httpx.AsyncClient(**kwargs)

    def url(self, path: str) -> str:
        return self.base + urllib.parse.quote(_normalize(path), safe="/")

    def _check(self, r: Any, path: str, ok: tuple[int, ...] = (200, 201, 204, 207)) -> None:
        if r.status_code in ok:
            return
        if r.status_code == 401:
            raise DavError("WebDAV 帳號或密碼錯誤（401）。請確認填的是 PikPak App WebDAV 頁面上的帳密。")
        if r.status_code == 404:
            raise DavError(f"找不到路徑：{_normalize(path)}")
        if r.status_code == 405 and r.request.method == "MKCOL":
            return  # 已存在
        raise DavError(f"WebDAV {r.request.method} {_normalize(path)} 失敗：HTTP {r.status_code} {r.text[:200]}")

    def _href_to_path(self, href: str) -> str:
        p = urllib.parse.unquote(urllib.parse.urlsplit(href).path)
        if self.base_path and p.startswith(self.base_path):
            p = p[len(self.base_path):]
        return _normalize(p)

    async def stat(self, path: str) -> dict[str, Any]:
        return (await self._propfind(path, 0))[0]

    async def list(self, path: str) -> list[dict[str, Any]]:
        me = _normalize(path)
        return [e for e in await self._propfind(path, 1) if e["path"] != me]

    async def _propfind(self, path: str, depth: int) -> list[dict[str, Any]]:
        r = await self.http.request(
            "PROPFIND", self.url(path), content=_PROPFIND_BODY,
            headers={"Depth": str(depth), "Content-Type": "application/xml; charset=utf-8"},
        )
        self._check(r, path)
        out = []
        for resp in ET.fromstring(r.content).iter(f"{DAV_NS}response"):
            href = resp.findtext(f"{DAV_NS}href") or ""
            prop: dict[str, Any] = {}
            for ps in resp.iter(f"{DAV_NS}propstat"):
                if "200" in (ps.findtext(f"{DAV_NS}status") or "200"):
                    pe = ps.find(f"{DAV_NS}prop")
                    for el in (pe if pe is not None else []):
                        prop[el.tag.replace(DAV_NS, "")] = el
            rt = prop.get("resourcetype")
            is_dir = rt is not None and rt.find(f"{DAV_NS}collection") is not None
            p = self._href_to_path(href)
            modified = prop["getlastmodified"].text if "getlastmodified" in prop else None
            if modified:
                try:
                    modified = email.utils.parsedate_to_datetime(modified).strftime("%Y-%m-%dT%H:%M:%SZ")
                except (TypeError, ValueError):
                    pass
            out.append({
                "path": p,
                "name": p.rsplit("/", 1)[-1],
                "id": None,
                "kind": "drive#folder" if is_dir else "drive#file",
                "size": None if is_dir else int((prop["getcontentlength"].text or 0) if "getcontentlength" in prop else 0),
                "mime_type": prop["getcontenttype"].text if "getcontenttype" in prop else None,
                "modified_time": modified,
                "created_time": prop["creationdate"].text if "creationdate" in prop else None,
            })
        return out

    async def exists(self, path: str) -> bool:
        try:
            await self.stat(path)
            return True
        except DavError as e:
            if "找不到路徑" in str(e):
                return False
            raise

    async def mkdirs(self, path: str) -> None:
        cur = ""
        for part in _normalize(path).strip("/").split("/"):
            if not part:
                continue
            cur += "/" + part
            r = await self.http.request("MKCOL", self.url(cur))
            if r.status_code == 405 or r.status_code == 301:
                continue  # 已存在
            self._check(r, cur)

    async def _transfer(self, method: str, src: str, dst: str, overwrite: bool) -> None:
        r = await self.http.request(
            method, self.url(src),
            headers={"Destination": self.url(dst), "Overwrite": "T" if overwrite else "F", "Depth": "infinity"},
        )
        if r.status_code == 412:
            raise DavError(f"目標已有同名項目：{_normalize(dst)}")
        self._check(r, src)

    async def move(self, src: str, dst: str, overwrite: bool = False) -> None:
        await self._transfer("MOVE", src, dst, overwrite)

    async def copy(self, src: str, dst: str, overwrite: bool = False) -> None:
        await self._transfer("COPY", src, dst, overwrite)

    async def download(self, path: str, local: Path) -> int:
        local.parent.mkdir(parents=True, exist_ok=True)
        tmp = local.with_name(local.name + ".part")
        n = 0
        async with self.http.stream("GET", self.url(path)) as r:
            if r.status_code != 200:
                await r.aread()
                self._check(r, path, ok=(200,))
            with open(tmp, "wb") as fh:
                async for chunk in r.aiter_bytes(CHUNK):
                    fh.write(chunk)
                    n += len(chunk)
        os.replace(tmp, local)
        return n

    async def upload(self, local: Path, path: str) -> int:
        size = local.stat().st_size

        async def body():
            with open(local, "rb") as fh:
                while chunk := fh.read(CHUNK):
                    yield chunk

        r = await self.http.put(self.url(path), content=body(), headers={"Content-Length": str(size)})
        self._check(r, path)
        return size


_dav: Dav | None = None


def get_dav() -> Dav:
    global _dav
    if _dav is None:
        s = _dav_settings()
        if s is None:
            raise _dav_missing()
        _dav = Dav(*s)
    return _dav


# ---------------------------------------------------------------------------
# 基本工具函式
# ---------------------------------------------------------------------------

CATEGORIES: dict[str, set[str]] = {
    "影片": {"mp4", "mkv", "avi", "mov", "wmv", "flv", "webm", "m4v", "ts", "m2ts", "rmvb", "rm", "mpg", "mpeg", "3gp", "vob"},
    "音樂": {"mp3", "flac", "wav", "aac", "m4a", "ogg", "wma", "ape", "opus", "alac", "dsf", "dff"},
    "圖片": {"jpg", "jpeg", "png", "gif", "webp", "bmp", "heic", "heif", "tif", "tiff", "svg", "raw", "cr2", "cr3", "nef", "arw", "dng", "psd"},
    "文件": {"pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "txt", "md", "csv", "odt", "ods", "odp", "rtf", "pages", "numbers", "key"},
    "電子書": {"epub", "mobi", "azw", "azw3", "djvu", "fb2", "cbz", "cbr"},
    "字幕": {"srt", "ass", "ssa", "vtt", "sub", "idx", "sup"},
    "壓縮檔": {"zip", "rar", "7z", "tar", "gz", "tgz", "bz2", "xz", "zst", "iso", "img"},
    "安裝檔": {"exe", "msi", "dmg", "pkg", "apk", "ipa", "deb", "rpm", "appimage", "xapk"},
    "種子": {"torrent"},
}
_EXT_TO_CAT = {ext: cat for cat, exts in CATEGORIES.items() for ext in exts}
OTHER = "其他"


def _is_folder(f: dict[str, Any]) -> bool:
    return "folder" in (f.get("kind") or "")


def _size(f: dict[str, Any]) -> int:
    try:
        return int(f.get("size") or 0)
    except (TypeError, ValueError):
        return 0


def _human_size(n: Any) -> str:
    try:
        size = float(n)
    except (TypeError, ValueError):
        return ""
    for unit in ("B", "KB", "MB", "GB", "TB", "PB"):
        if size < 1024 or unit == "PB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.2f} {unit}"
        size /= 1024
    return ""


def _split_ext(name: str) -> tuple[str, str]:
    """回傳 (主檔名, 副檔名含點)。只把 1–9 個英數字元的結尾當副檔名。"""
    m = re.match(r"^(.*?)(\.[A-Za-z0-9]{1,9})$", name)
    if m and m.group(1):
        return m.group(1), m.group(2)
    return name, ""


def _ext(name: str) -> str:
    return _split_ext(name)[1].lstrip(".").lower()


def _category(f: dict[str, Any]) -> str:
    cat = _EXT_TO_CAT.get(_ext(f.get("name") or ""))
    if cat:
        return cat
    mime = (f.get("mime_type") or "").lower()
    for prefix, c in (("video/", "影片"), ("audio/", "音樂"), ("image/", "圖片"), ("text/", "文件")):
        if mime.startswith(prefix):
            return c
    return OTHER


def _join(parent: str, name: str) -> str:
    return parent.rstrip("/") + "/" + name


def _normalize(path: str) -> str:
    parts = [p.strip() for p in path.split("/") if p.strip()]
    return "/" + "/".join(parts)


def _natural_key(s: str) -> list[Any]:
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]


def _brief(f: dict[str, Any], parent_path: str | None = None) -> dict[str, Any]:
    folder = _is_folder(f)
    out: dict[str, Any] = {
        "name": f.get("name"),
        "id": f.get("id"),
        "type": "folder" if folder else "file",
    }
    if parent_path is not None:
        out["path"] = _join(parent_path, f.get("name") or "")
    if not folder:
        out["size"] = _human_size(f.get("size"))
        out["category"] = _category(f)
    out["created"] = f.get("created_time")
    out["modified"] = f.get("modified_time")
    return out


def _plan_id(obj: Any) -> str:
    return hashlib.sha1(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:10]


def _chunks(items: list[Any], n: int = BATCH):
    for i in range(0, len(items), n):
        yield items[i : i + n]


async def resolve(client: PikPakApi, path_or_id: str | None, *, create: bool = False) -> str | None:
    """把 '/a/b' 路徑或檔案 id 轉成 id。根目錄回傳 None。"""
    if path_or_id is None:
        return None
    s = path_or_id.strip()
    if s in ("", "/"):
        return None
    if not s.startswith("/"):
        return s  # 視為 id
    norm = _normalize(s)
    parts = norm.strip("/").split("/")
    records = await client.path_to_id(norm, create=create)
    if len(records) != len(parts):
        found = "/" + "/".join(r["name"] for r in records)
        raise ValueError(f"找不到路徑：{norm}（最深只找到 {found}）")
    return records[-1]["id"]


async def resolve_many(client: PikPakApi, items: list[str]) -> list[str]:
    if not items:
        raise ValueError("沒有指定任何檔案")
    ids = []
    for item in items:
        fid = await resolve(client, item)
        if fid is None:
            raise ValueError("不能對根目錄本身做這個操作")
        ids.append(fid)
    return ids


def _require_path(path: str, what: str = "path") -> str:
    if not path.startswith("/"):
        raise ValueError(f"{what} 請用 / 開頭的完整路徑（例如 /下載），不要用 id")
    return _normalize(path)


def _invalidate_cache(client: PikPakApi) -> None:
    # 搬移、改名、刪除後，路徑→id 的快取和還沒掃完的分批掃描都會過期
    _scans.clear()
    try:
        client._path_id_cache.clear()
    except AttributeError:
        pass


async def _list_all(client: PikPakApi, parent_id: str | None, cap: int = 10000) -> list[dict[str, Any]]:
    files: list[dict[str, Any]] = []
    token = None
    while len(files) < cap:
        data = await client.file_list(size=min(500, cap - len(files)), parent_id=parent_id, next_page_token=token)
        files.extend(data.get("files", []))
        nxt = data.get("next_page_token")
        if not nxt or nxt == token:
            break
        token = nxt
    return files


class Scan:
    """遞迴掃描結果。大的雲端會分好幾次呼叫掃完，queue 記住還沒掃的資料夾。"""

    def __init__(self) -> None:
        self.entries: list[tuple[dict[str, Any], str, int]] = []  # (檔案, 完整路徑, 深度)
        self.children: dict[str | None, list[dict[str, Any]]] = {}  # 已掃描資料夾 → 子項目
        self.folder_paths: dict[str | None, str] = {}
        self.truncated = False
        self.queue: deque[tuple[str | None, str, int]] = deque()
        self.updated = 0.0
        self.calls = 0

    @property
    def files(self) -> list[tuple[dict[str, Any], str]]:
        return [(f, p) for f, p, _ in self.entries if not _is_folder(f)]

    @property
    def folders(self) -> list[tuple[dict[str, Any], str]]:
        return [(f, p) for f, p, _ in self.entries if _is_folder(f)]

    def meta(self) -> dict[str, Any]:
        out: dict[str, Any] = {"folders_scanned": len(self.children), "truncated": self.truncated}
        if self.truncated and self.queue:
            out["scan_progress"] = {
                "folders_done": len(self.children),
                "folders_waiting": len(self.queue),
                "batches_so_far": self.calls,
                "how_to_continue": "雲端太大，這次只掃了一部分。用完全相同的參數再呼叫一次這個工具，"
                "會從上次停下的地方接著掃（結果會累積），直到 truncated 變成 false。",
            }
        return out


# 分批掃描：每次呼叫最多掃這麼多資料夾或這麼多秒，沒掃完就存起來，下次同樣參數接著掃
SCAN_SECONDS = float(os.environ.get("PIKPAK_SCAN_SECONDS", "40"))
MAX_TOTAL_FOLDERS = int(os.environ.get("PIKPAK_MAX_TOTAL_FOLDERS", "50000"))
SCAN_RESUME_TTL = 30 * 60
_scans: dict[Any, Scan] = {}


def _scan_key(root_id: str | None, root_path: str, max_depth: int, max_items: int, skip_paths: set[str] | None) -> Any:
    return (root_id, root_path, max_depth, max_items, frozenset(skip_paths or ()))


async def _walk(
    client: PikPakApi,
    root_id: str | None,
    root_path: str,
    max_depth: int,
    max_items: int = 200000,
    skip_paths: set[str] | None = None,
) -> Scan:
    """廣度優先掃描。depth=1 是 root 底下那層。

    小的資料夾一次掃完；大的在達到每次上限（PIKPAK_MAX_FOLDERS 個資料夾或 PIKPAK_SCAN_SECONDS 秒）時先回傳
    部分結果（truncated=true），同樣參數再呼叫就接著掃。"""
    key = _scan_key(root_id, root_path, max_depth, max_items, skip_paths)
    now = time.monotonic()
    scan = _scans.get(key)
    if scan is None or now - scan.updated > SCAN_RESUME_TTL:
        scan = Scan()
        scan.folder_paths[root_id] = root_path
        scan.queue.append((root_id, root_path, 1))
    scan.calls += 1
    queue = scan.queue
    done_before = len(scan.children)
    deadline = now + SCAN_SECONDS
    scan.truncated = False
    while queue:
        scanned_now = len(scan.children) - done_before
        if scanned_now >= MAX_FOLDERS_PER_SCAN or (scanned_now and time.monotonic() > deadline):
            scan.truncated = True
            break
        if len(scan.children) >= MAX_TOTAL_FOLDERS:
            scan.truncated = True
            queue.clear()  # 總量上限：不再續掃
            break
        fid, fpath, depth = queue.popleft()
        kids = await _list_all(client, fid)
        scan.children[fid] = kids
        for f in kids:
            p = _join(fpath, f.get("name") or "")
            if skip_paths and p in skip_paths:
                continue
            scan.entries.append((f, p, depth))
            if _is_folder(f):
                scan.folder_paths[f.get("id")] = p
                if depth < max_depth:
                    queue.append((f.get("id"), p, depth + 1))
        if len(scan.entries) >= max_items:
            scan.truncated = bool(queue) or len(scan.entries) > max_items
            queue.clear()
            break
        if queue and THROTTLE:
            await asyncio.sleep(THROTTLE)
    scan.updated = time.monotonic()
    if scan.truncated and queue:
        _scans[key] = scan
    else:
        _scans.pop(key, None)
    return scan


def _clamp(v: int, lo: int, hi: int) -> int:
    return max(lo, min(v, hi))


# ---------------------------------------------------------------------------
# 檔名清理
# ---------------------------------------------------------------------------

_TLD = r"(?:com|net|org|cc|tv|me|xyz|top|vip|la|io|cn|info|biz|club|site|online|live|pw|ws|in|co|tw|hk)"
_AD_HINT = re.compile(
    r"(www\.|https?://|\.%s\b|@|论坛|論壇|首发|首發|发布|發佈|發布|电影天堂|電影天堂|阳光电影|陽光電影|"
    r"网址|網址|公众号|公眾號|微信|qq群|資源站|资源站|下载站|下載站|最新地址|免费|免費)" % _TLD,
    re.I,
)
_BRACKET = re.compile(r"[\[【\(（「『〖]([^\[\]【】\(\)（）「」『』〖〗]*)[\]】\)）」』〗]")
# 裸網址：有 www. / http 前綴，或是不太可能出現在片名裡的網域結尾
_STRONG_TLD = r"(?:com|net|org|xyz|top|vip|cn|info|club|site|online|biz)"
_BARE_DOMAIN = re.compile(
    r"(?:(?:https?://)?www\.[A-Za-z0-9-]{2,}\.%s|(?:https?://)?[A-Za-z0-9-]{2,}\.%s)(?![A-Za-z])" % (_TLD, _STRONG_TLD),
    re.I,
)


def clean_name(name: str, is_folder: bool = False) -> str:
    """去掉檔名裡的網站廣告、網址標籤，整理多餘的空白和符號。保留發佈組標籤如 [SubsPlease]。"""
    stem, ext = (name, "") if is_folder else _split_ext(name)
    stem = _BRACKET.sub(lambda m: "" if _AD_HINT.search(m.group(1)) else m.group(0), stem)
    # 只在開頭或結尾出現的裸網址才刪，避免誤刪片名裡的字
    stem = re.sub(r"^\s*" + _BARE_DOMAIN.pattern + r"[\s._\-]*", "", stem, flags=re.I)
    stem = re.sub(r"[\s._\-]*" + _BARE_DOMAIN.pattern + r"\s*$", "", stem, flags=re.I)
    stem = re.sub(r"^@\S+\s+", "", stem)  # 開頭的 @帳號 / @公眾號
    stem = re.sub(r"\s{2,}", " ", stem)
    stem = re.sub(r"\.{2,}", ".", stem)
    stem = re.sub(r"^[\s._\-]+|[\s._\-]+$", "", stem)
    if not stem:
        return name
    return stem + ext


# ---------------------------------------------------------------------------
# MCP tools
# ---------------------------------------------------------------------------

READ = ToolAnnotations(readOnlyHint=True, openWorldHint=True)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=True)


def tool(**kwargs: Any):
    """mcp.tool 的包裝：把預期中的錯誤（路徑不存在、沒設帳密、PikPak 回錯）原文傳給 Claude，
    而不是只顯示「Error executing tool」。"""

    def deco(fn):
        @functools.wraps(fn)
        async def wrapper(*a, **kw):
            try:
                return await fn(*a, **kw)
            except (ValueError, RuntimeError, PikpakException, OSError, httpx.HTTPError) as e:
                raise ToolError(str(e)) from e

        return mcp.tool(**kwargs)(wrapper)

    return deco


# ---- 瀏覽與查詢 -------------------------------------------------------------


@tool(annotations=READ)
async def pikpak_list(
    path: str = "/",
    sort_by: Literal["name", "size", "modified", "created"] = "name",
    only: Literal["all", "folders", "files"] = "all",
    limit: int = 200,
    page_token: str | None = None,
) -> dict[str, Any]:
    """列出 PikPak 資料夾內容。

    path: 資料夾路徑（如 "/電影"）或資料夾 id，預設根目錄。
    sort_by: name（資料夾在前、自然排序）、size（大到小）、modified / created（新到舊）。
    only: all、folders 或 files。
    limit: 每頁筆數（1–500）。
    page_token: 上次結果的 next_page_token，用來翻頁。
    """
    if _use_dav():
        base = _require_path(path)
        raw = await get_dav().list(base)
        page_token = None
        data: dict[str, Any] = {"files": raw[: _clamp(limit, 1, 10000)]}
    else:
        client = await get_client()
        parent_id = await resolve(client, path)
        data = await client.file_list(size=_clamp(limit, 1, 500), parent_id=parent_id, next_page_token=page_token)
        base = _normalize(path) if path.startswith("/") else None
    return _list_result(path, base, data, sort_by, only)


def _list_result(path: str, base: str | None, data: dict[str, Any], sort_by: str, only: str) -> dict[str, Any]:
    raw = list(data.get("files", []))
    if only == "folders":
        raw = [f for f in raw if _is_folder(f)]
    elif only == "files":
        raw = [f for f in raw if not _is_folder(f)]
    if sort_by == "size":
        raw.sort(key=_size, reverse=True)
    elif sort_by in ("modified", "created"):
        raw.sort(key=lambda f: f.get(f"{sort_by}_time") or "", reverse=True)
    else:
        raw.sort(key=lambda f: (not _is_folder(f), _natural_key(f.get("name") or "")))
    items = [_brief(f, base) for f in raw]
    return {
        "path": base or path,
        "count": len(items),
        "items": items,
        "next_page_token": data.get("next_page_token") or None,
    }


@tool(annotations=READ)
async def pikpak_file_info(file: str) -> dict[str, Any]:
    """查看單一檔案或資料夾的詳細資訊（大小、時間、雜湊、類型、所在資料夾 id 等）。file 為路徑或 id。"""
    if _use_dav():
        norm = _require_path(file, "file")
        if norm == "/":
            raise ValueError("根目錄沒有詳細資訊，請用 pikpak_list")
        f = await get_dav().stat(norm)
        out = _brief(f, None)
        out.update({"path": norm, "size_bytes": f["size"], "mime_type": f["mime_type"], "via": "webdav"})
        return out
    client = await get_client()
    fid = await resolve(client, file)
    if fid is None:
        raise ValueError("根目錄沒有詳細資訊，請用 pikpak_folder_overview")
    f = await client.offline_file_info(fid)
    out = _brief(f, None)
    if file.startswith("/"):
        out["path"] = _normalize(file)
    out.update(
        {
            "size_bytes": _size(f) if not _is_folder(f) else None,
            "mime_type": f.get("mime_type"),
            "hash": f.get("hash"),
            "parent_id": f.get("parent_id") or None,
            "starred": "STAR" in json.dumps(f.get("tags") or f.get("system_tags") or ""),
        }
    )
    medias = f.get("medias") or []
    if medias:
        v = (medias[0].get("video") or {})
        out["video"] = {k: v.get(k) for k in ("width", "height", "duration", "video_codec", "audio_codec") if v.get(k)}
    return out


@tool(annotations=READ)
async def pikpak_search(
    keyword: str,
    path: str = "/",
    category: str | None = None,
    max_depth: int = 4,
    max_results: int = 100,
) -> dict[str, Any]:
    """在資料夾底下用檔名關鍵字搜尋（不分大小寫，逐層往下找）。

    keyword: 檔名包含的文字；多個關鍵字用空白分開，必須全部符合。可留空搭配 category 使用。
    path: 從哪個資料夾開始找，預設根目錄。
    category: 只找某類檔案：影片、音樂、圖片、文件、電子書、字幕、壓縮檔、安裝檔、種子、其他、資料夾。
    max_depth: 往下找幾層（1–8）。
    max_results: 最多回傳幾筆（1–500）。
    """
    client = await get_client()
    start = _normalize(path) if path.startswith("/") else "/"
    scan = await _walk(client, await resolve(client, path), start, _clamp(max_depth, 1, 8))
    words = [w.lower() for w in keyword.split() if w]
    results = []
    for f, p, _ in scan.entries:
        name = (f.get("name") or "").lower()
        if not all(w in name for w in words):
            continue
        if category:
            if category == "資料夾":
                if not _is_folder(f):
                    continue
            elif _is_folder(f) or _category(f) != category:
                continue
        results.append(_brief(f, p.rsplit("/", 1)[0] or "/"))
    results.sort(key=lambda x: _natural_key(x["path"]))
    cap = _clamp(max_results, 1, 500)
    return {
        "keyword": keyword,
        "category": category,
        "count": len(results),
        "items": results[:cap],
        "more_not_shown": max(0, len(results) - cap),
        **scan.meta(),
    }


@tool(annotations=READ)
async def pikpak_folder_overview(path: str = "/", max_depth: int = 4, top: int = 10) -> dict[str, Any]:
    """資料夾健檢：總檔案數與大小、各類型佔比、最大的檔案、最佔空間的子資料夾、
    最近新增的檔案、空資料夾數量。整理前先用這個掌握全貌。

    path: 資料夾路徑或 id，預設根目錄。
    max_depth: 往下掃幾層（1–8），越深越完整但越慢。
    top: 各排行榜列幾筆（1–50）。
    """
    client = await get_client()
    start = _normalize(path) if path.startswith("/") else "/"
    root_id = await resolve(client, path)
    scan = await _walk(client, root_id, start, _clamp(max_depth, 1, 8))
    top = _clamp(top, 1, 50)

    files = scan.files
    total = sum(_size(f) for f, _ in files)
    by_cat: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for f, _ in files:
        c = by_cat[_category(f)]
        c[0] += 1
        c[1] += _size(f)

    # 直接子資料夾的總大小
    sub_size: dict[str, int] = defaultdict(int)
    sub_count: dict[str, int] = defaultdict(int)
    for f, p in files:
        rel = p[len(start.rstrip("/")) + 1 :]
        if "/" in rel:
            first = rel.split("/", 1)[0]
            sub_size[first] += _size(f)
            sub_count[first] += 1

    empties = _empty_folders(scan)
    return {
        "path": start,
        "files": len(files),
        "folders": len(scan.folders),
        "total_size": _human_size(total),
        "by_category": [
            {"category": k, "files": v[0], "size": _human_size(v[1]), "percent": round(v[1] * 100 / total, 1) if total else 0}
            for k, v in sorted(by_cat.items(), key=lambda kv: -kv[1][1])
        ],
        "largest_files": [
            {"path": p, "size": _human_size(_size(f)), "id": f.get("id")}
            for f, p in sorted(files, key=lambda x: -_size(x[0]))[:top]
        ],
        "largest_subfolders": [
            {"name": k, "size": _human_size(v), "files": sub_count[k]}
            for k, v in sorted(sub_size.items(), key=lambda kv: -kv[1])[:top]
        ],
        "recently_added": [
            {"path": p, "created": f.get("created_time"), "size": _human_size(_size(f))}
            for f, p in sorted(files, key=lambda x: x[0].get("created_time") or "", reverse=True)[:top]
        ],
        "empty_folders": len(empties),
        "files_in_root_level": sum(1 for f, p, d in scan.entries if d == 1 and not _is_folder(f)),
        **scan.meta(),
    }


@tool(annotations=READ)
async def pikpak_largest_files(path: str = "/", top: int = 30, min_size_mb: float = 0, category: str | None = None, max_depth: int = 6) -> dict[str, Any]:
    """找出最佔空間的檔案，方便清空間。

    top: 列幾筆（1–200）。min_size_mb: 只列大於這個大小（MB）的檔案。
    category: 只看某類（影片、壓縮檔…）。max_depth: 往下掃幾層（1–8）。
    """
    client = await get_client()
    start = _normalize(path) if path.startswith("/") else "/"
    scan = await _walk(client, await resolve(client, path), start, _clamp(max_depth, 1, 8))
    min_bytes = int(min_size_mb * 1024 * 1024)
    files = [(f, p) for f, p in scan.files if _size(f) >= min_bytes and (not category or _category(f) == category)]
    files.sort(key=lambda x: -_size(x[0]))
    shown = files[: _clamp(top, 1, 200)]
    return {
        "count_matching": len(files),
        "size_matching": _human_size(sum(_size(f) for f, _ in files)),
        "items": [{"path": p, "id": f.get("id"), "size": _human_size(_size(f)), "category": _category(f)} for f, p in shown],
        **scan.meta(),
    }


@tool(annotations=READ)
async def pikpak_find_duplicates(
    path: str = "/",
    by: Literal["content", "name_and_size", "name"] = "content",
    max_depth: int = 6,
    min_size_mb: float = 0,
    max_groups: int = 50,
) -> dict[str, Any]:
    """找重複的檔案和整個重複的資料夾。每組標出建議保留的一份，其他是可刪除的候選。
    這個工具只找、不刪；要刪請先給使用者看清單並取得同意，再用 pikpak_trash。

    保留規則：保留最早上傳的那份；幾份是同一批上傳（時間相差幾秒內）時，改保留名稱沒有
    「(1)」「copy」「副本」這類標記、路徑最短的那份。
    整個資料夾內容完全相同時，列在 duplicate_folders（刪資料夾就好），裡面的檔案不再重複列在 groups。

    by: content（雜湊＋大小都相同，最準）、name_and_size（同名且同大小）、name（只看檔名，不判斷資料夾）。
    min_size_mb: 忽略小於這個大小的檔案。
    max_groups: 最多列幾組檔案（依可省下的空間排序）。
    大的雲端會分批掃描：結果 truncated=true 時，用同樣參數再呼叫一次接著掃。
    """
    client = await get_client()
    start = _normalize(path) if path.startswith("/") else "/"
    scan = await _walk(client, await resolve(client, path), start, _clamp(max_depth, 1, 8))
    min_bytes = int(min_size_mb * 1024 * 1024)
    no_hash = 0
    file_key: dict[str, Any] = {}  # 檔案 id → 比對用的 key
    for f, p in scan.files:
        if by == "content":
            h = f.get("hash")
            if not h:
                no_hash += 1
                continue
            file_key[f.get("id") or p] = ("h", h.upper(), _size(f))
        elif by == "name_and_size":
            file_key[f.get("id") or p] = ((f.get("name") or "").lower(), _size(f))
        else:
            file_key[f.get("id") or p] = (f.get("name") or "").lower()

    # ---- 整個資料夾重複 ----
    folder_out: list[dict[str, Any]] = []
    removed_folders: list[str] = []
    if by != "name" and not scan.truncated:
        folder_out, removed_folders = _duplicate_folders(scan, file_key, min_bytes)

    def under_removed(p: str) -> bool:
        return any(p.startswith(r + "/") for r in removed_folders)

    # ---- 單一檔案重複 ----
    groups: dict[Any, list[tuple[dict[str, Any], str]]] = defaultdict(list)
    for f, p in scan.files:
        k = file_key.get(f.get("id") or p)
        if k is None or _size(f) < min_bytes:
            continue
        groups[k].append((f, p))

    out = []
    wasted_total = 0
    for members in groups.values():
        if len(members) < 2:
            continue
        # 已經被「整個資料夾重複」涵蓋的：刪掉的資料夾裡那份不用再列
        rest = [m for m in members if not under_removed(m[1])]
        if len(rest) < 2:
            continue
        keep, dupes = _pick_keep(rest, lambda m: (m[0].get("created_time"), m[1]))
        wasted = sum(_size(f) for f, _ in dupes)
        wasted_total += wasted
        out.append(
            {
                "name": keep[0].get("name"),
                "copies": len(rest),
                "each_size": _human_size(_size(keep[0])),
                "reclaimable": _human_size(wasted),
                "_wasted": wasted,
                "keep": {"path": keep[1], "id": keep[0].get("id"), "created": keep[0].get("created_time")},
                "duplicates": [{"path": p, "id": f.get("id"), "created": f.get("created_time")} for f, p in dupes],
            }
        )
    out.sort(key=lambda g: -g["_wasted"])
    for g in out:
        del g["_wasted"]
    folder_wasted = sum(g["_wasted"] for g in folder_out)
    for g in folder_out:
        del g["_wasted"]
    cap = _clamp(max_groups, 1, 500)
    result = {
        "method": by,
        "match_rule": {"content": "雜湊與大小都相同", "name_and_size": "檔名與大小都相同", "name": "檔名相同"}[by],
        "total_reclaimable": _human_size(wasted_total + folder_wasted),
        "duplicate_folders_found": len(folder_out),
        "folders_reclaimable": _human_size(folder_wasted),
        "duplicate_folders": folder_out[:100],
        "groups_found": len(out),
        "files_reclaimable": _human_size(wasted_total),
        "groups": out[:cap],
        "duplicate_ids_shown": [d["id"] for g in folder_out[:100] for d in g["duplicates"]]
        + [d["id"] for g in out[:cap] for d in g["duplicates"]],
        **scan.meta(),
    }
    if scan.truncated:
        result["note"] = "掃描還沒完成，整個資料夾重複要等全部掃完才會判斷；目前的檔案結果也只涵蓋已掃描的部分。"
    if by == "content" and no_hash:
        result["files_without_hash"] = no_hash
    return result


_COPY_MARK = re.compile(
    r"(\s*[\(（]\d{1,3}[\)）]$|[\s_\-]+copy(\s*\d+)?$|\s*副本(\s*\d+)?$|\s*-\s*コピー(\s*\(\d+\))?$|\s*复制$|\s*複製$)",
    re.I,
)
SAME_BATCH_SECONDS = 5


def _copy_marks(path: str) -> int:
    """路徑裡有幾層名稱帶「(1)」「copy」「副本」這類複製標記（不看副檔名）。"""
    n = 0
    for part in path.strip("/").split("/"):
        stem = _split_ext(part)[0]
        if _COPY_MARK.search(stem):
            n += 1
    return n


def _ts(s: str | None) -> float:
    if not s:
        return float("inf")
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return float("inf")


def _pick_keep(members: list[Any], info) -> tuple[Any, list[Any]]:
    """保留最早上傳的；跟最早那份同一批（相差 SAME_BATCH_SECONDS 秒內）的，比名稱：
    複製標記少的優先，再來路徑短的。info(m) 回傳 (created_time, path)。"""
    earliest = min(_ts(info(m)[0]) for m in members)
    batch = [m for m in members if _ts(info(m)[0]) - earliest <= SAME_BATCH_SECONDS]
    keep = min(batch, key=lambda m: (_copy_marks(info(m)[1]), len(info(m)[1]), _ts(info(m)[0]), info(m)[1]))
    return keep, [m for m in members if m is not keep]


def _duplicate_folders(scan: Scan, file_key: dict[str, Any], min_bytes: int) -> tuple[list[dict[str, Any]], list[str]]:
    """找內容完全相同的資料夾（整棵子樹裡每個檔案的比對 key 都一樣，名稱可以不同）。
    只報最上層的那組，也排除「資料夾和它唯一的子資料夾」這種包含關係。"""
    folders = {f.get("id"): (f, p) for f, p in scan.folders}
    sig: dict[str, Any] = {}
    stats: dict[str, tuple[int, int]] = {}

    def compute(fid: str) -> Any:
        if fid in sig:
            return sig[fid]
        kids = scan.children.get(fid)
        if kids is None:  # 沒掃到（超過深度）→ 不確定，不判斷
            sig[fid] = None
            return None
        keys: list[Any] = []
        n = size = 0
        for k in kids:
            if _is_folder(k):
                s = compute(k.get("id"))
                if s is None:
                    sig[fid] = None
                    return None
                keys.extend(s)
                n += stats[k.get("id")][0]
                size += stats[k.get("id")][1]
            else:
                key = file_key.get(k.get("id") or "")
                if key is None:  # 沒有雜湊的檔案 → 無法確認，不判斷
                    sig[fid] = None
                    return None
                keys.append(key)
                n += 1
                size += _size(k)
        sig[fid] = tuple(sorted(keys, key=repr))
        stats[fid] = (n, size)
        return sig[fid]

    by_sig: dict[Any, list[str]] = defaultdict(list)
    for fid in folders:
        s = compute(fid)
        if s and stats[fid][1] >= max(min_bytes, 1):
            by_sig[s].append(fid)

    def is_ancestor(a: str, b: str) -> bool:
        return b.startswith(a.rstrip("/") + "/")

    raw_groups = []
    for fids in by_sig.values():
        if len(fids) < 2:
            continue
        # 去掉包含關係：只留彼此不互相包含的資料夾（保留路徑較深的那個，等於只算真正的副本）
        paths = sorted((folders[i][1], i) for i in fids)
        kept: list[tuple[str, str]] = []
        for p, i in paths:
            kept = [(kp, ki) for kp, ki in kept if not is_ancestor(kp, p)]
            if not any(is_ancestor(kp, p) or is_ancestor(p, kp) for kp, _ in kept):
                kept.append((p, i))
        if len(kept) >= 2:
            raw_groups.append([i for _, i in kept])

    # 大的先處理（上層資料夾一定比子資料夾大）；已經決定要刪的資料夾裡面的成員不再算
    raw_groups.sort(key=lambda g: (-stats[g[0]][1], min(folders[i][1].count("/") for i in g)))
    out, removed = [], []
    for g in raw_groups:
        members = [folders[i] for i in g if not any(is_ancestor(r, folders[i][1]) for r in removed)]
        if len(members) < 2:
            continue
        keep, dupes = _pick_keep(members, lambda m: (m[0].get("created_time"), m[1]))
        n, size = stats[keep[0].get("id")]
        wasted = size * len(dupes)
        removed.extend(p for _, p in dupes)
        out.append({
            "keep": {"path": keep[1], "id": keep[0].get("id"), "created": keep[0].get("created_time")},
            "duplicates": [{"path": p, "id": f.get("id"), "created": f.get("created_time")} for f, p in dupes],
            "files_each": n,
            "size_each": _human_size(size),
            "reclaimable": _human_size(wasted),
            "_wasted": wasted,
        })
    out.sort(key=lambda g: -g["_wasted"])
    return out, removed


def _empty_folders(scan: Scan) -> list[tuple[dict[str, Any], str]]:
    """找出「實際上是空的」資料夾（裡面什麼都沒有，或只有空資料夾），只回傳最上層的那個。"""
    memo: dict[str, bool] = {}

    def empty(fid: str) -> bool:
        if fid in memo:
            return memo[fid]
        kids = scan.children.get(fid)
        if kids is None:  # 沒掃到（超過深度），無法確定
            memo[fid] = False
        else:
            memo[fid] = all(_is_folder(k) and empty(k.get("id")) for k in kids)
        return memo[fid]

    result = []
    for f, p in scan.folders:
        if not empty(f.get("id")):
            continue
        parent = p.rsplit("/", 1)[0] or "/"
        parent_id = next((i for i, pp in scan.folder_paths.items() if pp == parent), None)
        if parent_id is not None and parent_id in scan.children and parent_id in memo and memo[parent_id]:
            continue  # 上層也是空的，只報上層
        result.append((f, p))
    return result


@tool(annotations=READ)
async def pikpak_recent(limit: int = 30) -> dict[str, Any]:
    """最近的雲端硬碟動態（新增、離線下載完成、上傳等），由新到舊。"""
    client = await get_client()
    data = await client.events(size=_clamp(limit, 1, 200))
    keys = ("type", "type_name", "file_name", "file_id", "created_time", "label", "source")
    events = [{k: e.get(k) for k in keys if e.get(k)} for e in data.get("events", [])]
    return {"count": len(events), "events": events}


@tool(annotations=READ)
async def pikpak_quota() -> dict[str, Any]:
    """查看 PikPak 空間用量、垃圾桶大小、會員狀態與流量額度。"""
    client = await get_client()
    quota = (await client.get_quota_info()).get("quota", {})
    used, limit = _size({"size": quota.get("usage")}), _size({"size": quota.get("limit")})
    out: dict[str, Any] = {
        "used": _human_size(used),
        "total": _human_size(limit),
        "free": _human_size(max(limit - used, 0)) if limit else None,
        "percent_used": round(used * 100 / limit, 1) if limit else None,
        "trash": _human_size(quota.get("usage_in_trash")),
    }
    try:
        vip = await client.vip_info()
        out["vip"] = (vip or {}).get("data", vip)
    except Exception as e:
        out["vip_error"] = str(e)
    try:
        out["transfer_quota"] = await client.get_transfer_quota()
    except Exception as e:
        out["transfer_quota_error"] = str(e)
    return out


@tool(annotations=READ)
async def pikpak_download_link(file: str) -> dict[str, Any]:
    """取得檔案的直接下載連結與串流連結（連結有時效，通常幾小時內有效）。file 為路徑或 id。"""
    client = await get_client()
    fid = await resolve(client, file)
    if fid is None:
        raise ValueError("請指定一個檔案，不是根目錄")
    info = await client.get_download_url(fid)
    if _is_folder(info):
        raise ValueError("這是資料夾，無法直接下載；請對裡面的檔案個別取得連結")
    streams = []
    for m in info.get("medias") or []:
        link = (m.get("link") or {}).get("url")
        if link:
            streams.append({"quality": m.get("media_name"), "url": link})
    return {
        "name": info.get("name"),
        "size": _human_size(info.get("size")),
        "download_url": info.get("web_content_link"),
        "stream_urls": streams,
    }


# ---- 離線下載 ---------------------------------------------------------------


@tool(annotations=WRITE)
async def pikpak_offline_download(urls: list[str], folder: str | None = None, name: str | None = None) -> dict[str, Any]:
    """新增離線下載任務，可一次丟多個連結（磁力 magnet:、http(s)、ed2k、thunder 等）。

    urls: 連結清單；單一字串裡用換行分隔的多個連結也會被拆開。
    folder: 存到哪個資料夾（路徑或 id），不存在會自動建立；不填則存到 PikPak 預設位置。
    name: 自訂檔名（只在單一連結時有效）。
    """
    links = [u.strip() for raw in urls for u in re.split(r"[\r\n]+", raw) if u.strip()]
    if not links:
        raise ValueError("沒有可下載的連結")
    client = await get_client()
    parent_id = await resolve(client, folder, create=True) if folder else None
    results = []
    for i, url in enumerate(links):
        try:
            data = await client.offline_download(url, parent_id=parent_id, name=name if len(links) == 1 else None)
            task = data.get("task") or {}
            results.append(
                {
                    "url": url[:120],
                    "ok": True,
                    "task_id": task.get("id"),
                    "file_id": task.get("file_id"),
                    "name": task.get("file_name") or task.get("name"),
                    "phase": (task.get("phase") or "").replace("PHASE_TYPE_", "").lower() or None,
                }
            )
        except Exception as e:
            results.append({"url": url[:120], "ok": False, "error": str(e)})
        if i < len(links) - 1 and THROTTLE:
            await asyncio.sleep(THROTTLE)
    return {
        "added": sum(r["ok"] for r in results),
        "failed": sum(not r["ok"] for r in results),
        "folder": folder or "(預設位置)",
        "tasks": results,
    }


@tool(annotations=READ)
async def pikpak_offline_tasks(
    status: Literal["active", "running", "error", "complete", "pending", "all"] = "active",
    limit: int = 50,
) -> dict[str, Any]:
    """查看離線下載任務。status: active（下載中＋失敗＋等待中，預設）、running、error、complete、pending、all。"""
    phases = {
        "running": ["PHASE_TYPE_RUNNING"],
        "error": ["PHASE_TYPE_ERROR"],
        "complete": ["PHASE_TYPE_COMPLETE"],
        "pending": ["PHASE_TYPE_PENDING"],
        "active": ["PHASE_TYPE_RUNNING", "PHASE_TYPE_ERROR", "PHASE_TYPE_PENDING"],
        "all": ["PHASE_TYPE_RUNNING", "PHASE_TYPE_ERROR", "PHASE_TYPE_COMPLETE", "PHASE_TYPE_PENDING"],
    }[status]
    client = await get_client()
    data = await client.offline_list(size=_clamp(limit, 1, 500), phase=phases)
    tasks = [
        {
            "task_id": t.get("id"),
            "name": t.get("file_name") or t.get("name"),
            "file_id": t.get("file_id"),
            "phase": (t.get("phase") or "").replace("PHASE_TYPE_", "").lower(),
            "progress": t.get("progress"),
            "size": _human_size(t.get("file_size")),
            "message": t.get("message"),
            "created": t.get("created_time"),
        }
        for t in data.get("tasks", [])
    ]
    counts: dict[str, int] = defaultdict(int)
    for t in tasks:
        counts[t["phase"]] += 1
    return {"status": status, "count": len(tasks), "by_phase": dict(counts), "tasks": tasks}


@tool(annotations=WRITE)
async def pikpak_retry_task(task_ids: list[str]) -> dict[str, Any]:
    """重試失敗的離線下載任務（可多個）。"""
    client = await get_client()
    results = []
    for tid in task_ids:
        try:
            await client.offline_task_retry(tid)
            results.append({"task_id": tid, "ok": True})
        except Exception as e:
            results.append({"task_id": tid, "ok": False, "error": str(e)})
    return {"retried": sum(r["ok"] for r in results), "results": results}


# ---- 基本檔案操作 ----------------------------------------------------------


@tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=True, openWorldHint=True))
async def pikpak_create_folder(path: str) -> dict[str, Any]:
    """建立資料夾（可一次建多層，如 "/課程/熱力學/講義"）。已存在就直接回傳它。"""
    norm = _require_path(path)
    if _use_dav():
        await get_dav().mkdirs(norm)
        return {"path": norm, "via": "webdav"}
    client = await get_client()
    fid = await resolve(client, norm, create=True)
    return {"path": norm, "id": fid}


@tool(annotations=WRITE)
async def pikpak_rename(file: str, new_name: str) -> dict[str, Any]:
    """重新命名單一檔案或資料夾。file 為路徑或 id。批次改名請用 pikpak_batch_rename。"""
    if not new_name.strip() or "/" in new_name:
        raise ValueError("新名稱不能是空的，也不能含有 /")
    if _use_dav():
        src = _require_path(file, "file")
        if src == "/":
            raise ValueError("不能重新命名根目錄")
        dst = _join(src.rsplit("/", 1)[0] or "/", new_name.strip())
        await get_dav().move(src, dst)
        return {"path": dst, "new_name": new_name.strip(), "via": "webdav"}
    client = await get_client()
    fid = await resolve(client, file)
    if fid is None:
        raise ValueError("不能重新命名根目錄")
    data = await client.file_rename(fid, new_name.strip())
    _invalidate_cache(client)
    return {"id": fid, "new_name": (data.get("file") or data).get("name", new_name)}


@tool(annotations=WRITE)
async def pikpak_move(items: list[str], to_folder: str) -> dict[str, Any]:
    """把檔案或資料夾搬到另一個資料夾（目標路徑不存在會自動建立）。

    items: 要搬的路徑或 id 清單。to_folder: 目標資料夾路徑或 id；"/" 為根目錄。
    """
    if _use_dav():
        n = await _dav_transfer("move", items, to_folder)
        return {"moved": n, "to": _normalize(to_folder), "via": "webdav"}
    client = await get_client()
    ids = await resolve_many(client, items)
    dest = await resolve(client, to_folder, create=True)
    if dest is not None and dest in ids:
        raise ValueError("不能把資料夾搬進它自己")
    for chunk in _chunks(ids):
        await client.file_batch_move(chunk, to_parent_id=dest)
    _invalidate_cache(client)
    return {"moved": len(ids), "to": to_folder}


@tool(annotations=WRITE)
async def pikpak_copy(items: list[str], to_folder: str) -> dict[str, Any]:
    """把檔案或資料夾複製到另一個資料夾（目標路徑不存在會自動建立）。"""
    if _use_dav():
        n = await _dav_transfer("copy", items, to_folder)
        return {"copied": n, "to": _normalize(to_folder), "via": "webdav"}
    client = await get_client()
    ids = await resolve_many(client, items)
    dest = await resolve(client, to_folder, create=True)
    for chunk in _chunks(ids):
        await client.file_batch_copy(chunk, to_parent_id=dest)
    _invalidate_cache(client)
    return {"copied": len(ids), "to": to_folder}


@tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True, openWorldHint=True))
async def pikpak_trash(items: list[str]) -> dict[str, Any]:
    """把檔案或資料夾移到 PikPak 垃圾桶（可用 pikpak_restore 救回）。

    重要：呼叫前必須先在對話中列出要刪的項目，並取得使用者明確同意。
    本伺服器刻意不提供永久刪除，也不提供清空垃圾桶。
    """
    client = await get_client()
    ids = await resolve_many(client, items)
    for chunk in _chunks(ids):
        await client.delete_to_trash(chunk)
    _invalidate_cache(client)
    return {"trashed": len(ids), "ids": ids, "note": "已移到垃圾桶，可用 pikpak_restore 傳入這些 id 救回。"}


@tool(annotations=WRITE)
async def pikpak_restore(ids: list[str]) -> dict[str, Any]:
    """從垃圾桶救回檔案。ids 為 pikpak_trash 回傳的檔案 id。"""
    client = await get_client()
    for chunk in _chunks(ids):
        await client.untrash(chunk)
    _invalidate_cache(client)
    return {"restored": len(ids)}


@tool(annotations=WRITE)
async def pikpak_star(items: list[str], unstar: bool = False) -> dict[str, Any]:
    """幫檔案加星號（或用 unstar=true 取消），方便之後用 pikpak_starred 快速找到。"""
    client = await get_client()
    ids = await resolve_many(client, items)
    fn = client.file_batch_unstar if unstar else client.file_batch_star
    for chunk in _chunks(ids):
        await fn(chunk)
    return {"unstarred" if unstar else "starred": len(ids)}


@tool(annotations=READ)
async def pikpak_starred(limit: int = 100) -> dict[str, Any]:
    """列出所有加了星號的檔案與資料夾。"""
    client = await get_client()
    data = await client.file_star_list(size=_clamp(limit, 1, 500))
    items = [_brief(f) for f in data.get("files", [])]
    return {"count": len(items), "items": items}


# ---- 分享 -------------------------------------------------------------------


@tool(annotations=WRITE)
async def pikpak_share(items: list[str], with_password: bool = False, expiration_days: int = -1) -> dict[str, Any]:
    """建立分享連結。

    重要：拿到連結的人就能看到檔案，呼叫前先取得使用者同意。
    items: 要分享的路徑或 id。with_password: 是否加提取碼。expiration_days: 有效天數，-1 為永久。
    """
    client = await get_client()
    ids = await resolve_many(client, items)
    data = await client.file_batch_share(ids, need_password=with_password, expiration_days=expiration_days)
    return {
        "share_url": data.get("share_url"),
        "pass_code": data.get("pass_code") or None,
        "share_id": data.get("share_id"),
        "expires": "永久" if expiration_days == -1 else f"{expiration_days} 天",
    }


async def _share_info(client: PikPakApi, share_link: str, pass_code: str | None) -> tuple[str, dict[str, Any]]:
    m = re.search(r"/s/([^/?#\s]+)", share_link)
    if not m:
        raise ValueError("看不懂這個分享連結，格式應該像 https://mypikpak.com/s/XXXXXX")
    info = await client.get_share_info(share_link.strip(), pass_code=pass_code)
    if isinstance(info, Exception):
        raise ValueError(str(info))
    status = info.get("share_status")
    if status and status != "OK":
        raise ValueError(f"分享連結無法使用：{info.get('share_status_text') or status}（可能需要提取碼或已失效）")
    return m.group(1), info


@tool(annotations=READ)
async def pikpak_share_preview(share_link: str, pass_code: str | None = None) -> dict[str, Any]:
    """預覽別人的 PikPak 分享連結裡有什麼（轉存前先看）。pass_code 為提取碼，沒有就留空。"""
    client = await get_client()
    share_id, info = await _share_info(client, share_link, pass_code)
    files = [_brief(f) for f in info.get("files", [])]
    return {
        "share_id": share_id,
        "title": info.get("title") or (info.get("share_info") or {}).get("title"),
        "count": len(files),
        "total_size": _human_size(sum(_size(f) for f in info.get("files", []))),
        "items": files,
    }


@tool(annotations=WRITE)
async def pikpak_save_share(share_link: str, pass_code: str | None = None, file_ids: list[str] | None = None) -> dict[str, Any]:
    """把別人的 PikPak 分享轉存到自己的雲端（存到 PikPak 預設的轉存位置）。

    file_ids: 只轉存其中幾個（id 從 pikpak_share_preview 取得）；不填就全部轉存。
    轉存後可以用 pikpak_recent 找到它們，再用 pikpak_move 搬到想要的資料夾。
    """
    client = await get_client()
    share_id, info = await _share_info(client, share_link, pass_code)
    all_files = info.get("files", [])
    ids = file_ids or [f.get("id") for f in all_files]
    if not ids:
        raise ValueError("這個分享裡沒有檔案")
    data = await client.restore(share_id, info.get("pass_code_token") or "", ids)
    names = [f.get("name") for f in all_files if f.get("id") in set(ids)]
    return {"saved": len(ids), "names": names, "restore_status": data.get("restore_status"), "task_id": data.get("restore_task_id")}


# ---- 整理：依類型歸檔、批次改名、清空資料夾 -------------------------------


@tool(annotations=WRITE)
async def pikpak_organize(
    path: str,
    by: Literal["type", "extension", "month", "year"] = "type",
    target_root: str | None = None,
    include_subfolders: bool = False,
    only_categories: list[str] | None = None,
    plan_id: str | None = None,
) -> dict[str, Any]:
    """自動歸檔：把資料夾裡散落的檔案依類型（影片／音樂／圖片／文件…）、副檔名或上傳月份分進子資料夾。

    兩步驟：
      1. 不帶 plan_id 呼叫 → 只回傳預覽（會搬哪些檔案、搬去哪）和 plan_id，什麼都不會動。
      2. 使用者看過預覽同意後，帶同一個 plan_id 再呼叫 → 真的執行。
         如果期間檔案有變動，plan_id 會對不上而拒絕執行，請重新預覽。

    path: 要整理的資料夾（請用 / 開頭的路徑）。
    by: type（類型，預設）、extension（副檔名，如 MKV/PDF）、month（上傳年月，如 2026-12）、year。
    target_root: 分類資料夾要建在哪裡，預設就建在 path 底下。
    include_subfolders: 是否連子資料夾裡的檔案也一起拉出來歸檔（會打散原本的資料夾結構，預設否）。
    only_categories: 只搬這些類型，例如 ["影片", "字幕"]；不填就全部。
    """
    root = _require_path(path)
    dest_root = _require_path(target_root, "target_root") if target_root else root
    client = await get_client()
    _invalidate_cache(client)
    root_id = await resolve(client, root)

    def bucket(f: dict[str, Any]) -> str:
        if by == "type":
            return _category(f)
        if by == "extension":
            return (_ext(f.get("name") or "") or "無副檔名").upper()
        t = f.get("created_time") or ""
        return (t[:7] if by == "month" else t[:4]) or "未知日期"

    if include_subfolders:
        scan = await _walk(client, root_id, root, max_depth=5)
        candidates = scan.files
        truncated = scan.truncated
    else:
        top_level = await _list_all(client, root_id)
        candidates = [(f, _join(root, f.get("name") or "")) for f in top_level if not _is_folder(f)]
        truncated = False

    # 目的地現有的檔名（避免撞名）
    dest_names: dict[str, set[str]] = {}

    async def names_in(folder_path: str) -> set[str]:
        if folder_path not in dest_names:
            try:
                fid = await resolve(client, folder_path)
                dest_names[folder_path] = {(x.get("name") or "").lower() for x in await _list_all(client, fid)}
            except ValueError:
                dest_names[folder_path] = set()
        return dest_names[folder_path]

    moves: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    for f, p in sorted(candidates, key=lambda x: _natural_key(x[1])):
        b = bucket(f)
        if only_categories and _category(f) not in only_categories:
            continue
        dest = _join(dest_root, b)
        current_parent = p.rsplit("/", 1)[0] or "/"
        if current_parent == dest:
            continue
        name_l = (f.get("name") or "").lower()
        taken = await names_in(dest)
        if name_l in taken:
            skipped.append({"path": p, "reason": f"{dest} 裡已經有同名檔案"})
            continue
        taken.add(name_l)
        moves.append({"id": f.get("id"), "from": p, "to": dest})

    pid = _plan_id(["organize", root, dest_root, by, moves])
    summary: dict[str, int] = defaultdict(int)
    for m in moves:
        summary[m["to"]] += 1

    if plan_id is None or plan_id != pid:
        result = {
            "mode": "preview",
            "plan_id": pid,
            "files_to_move": len(moves),
            "folders_to_use": dict(sorted(summary.items(), key=lambda kv: -kv[1])),
            "moves": [{"from": m["from"], "to": m["to"]} for m in moves[:80]],
            "more_moves_not_shown": max(0, len(moves) - 80),
            "skipped": skipped[:30],
            "scan_truncated": truncated,
            "next_step": "把預覽給使用者看；同意後帶 plan_id 再呼叫一次就會執行。" if moves else "沒有需要搬的檔案。",
        }
        if plan_id is not None:
            result["warning"] = "plan_id 對不上（檔案在預覽之後有變動），沒有執行。這是新的預覽，請重新確認。"
        return result

    # 執行
    grouped: dict[str, list[str]] = defaultdict(list)
    for m in moves:
        grouped[m["to"]].append(m["id"])
    done, errors = 0, []
    for dest, ids in grouped.items():
        try:
            dest_id = await resolve(client, dest, create=True)
            for chunk in _chunks(ids):
                await client.file_batch_move(chunk, to_parent_id=dest_id)
                done += len(chunk)
        except Exception as e:
            errors.append({"to": dest, "error": str(e)})
        if THROTTLE:
            await asyncio.sleep(THROTTLE)
    _invalidate_cache(client)
    return {"mode": "applied", "moved": done, "folders": dict(summary), "errors": errors}


@tool(annotations=WRITE)
async def pikpak_batch_rename(
    path: str,
    mode: Literal["clean", "replace", "regex", "template"] = "clean",
    find: str | None = None,
    replace_with: str = "",
    template: str | None = None,
    start: int = 1,
    name_contains: str | None = None,
    include_folders: bool = False,
    include_subfolders: bool = False,
    plan_id: str | None = None,
) -> dict[str, Any]:
    """批次改名，一樣是「先預覽、同意後帶 plan_id 執行」兩步驟。副檔名預設保留不動。

    mode:
      clean    — 清掉檔名裡的網站廣告與網址標籤（如【www.xxx.com】、[電影天堂…]），整理多餘空白與符號；
                 會保留發佈組標籤（如 [SubsPlease]）。
      replace  — 把 find 文字換成 replace_with（一般文字取代）。
      regex    — 用正規表示式 find 取代成 replace_with（可用 \\1 參照群組）。
      template — 依自然排序重新編號，template 可用 {n}（編號，自動補零）、{name}（原主檔名）、{ext}（副檔名），
                 例如 "S01E{n}{ext}" 或 "{n} - {name}{ext}"；start 為起始編號。
    name_contains: 只處理檔名含這段文字的項目。
    include_folders: 資料夾也一起改名（預設只改檔案）。
    include_subfolders: 連子資料夾裡的檔案一起處理（template 模式會分資料夾各自編號）。
    """
    root = _require_path(path)
    if mode in ("replace", "regex") and not find:
        raise ValueError("replace / regex 模式需要 find")
    if mode == "template" and not template:
        raise ValueError("template 模式需要 template，例如 \"S01E{n}{ext}\"")
    if mode == "regex":
        try:
            rx = re.compile(find or "")
        except re.error as e:
            raise ValueError(f"正規表示式有誤：{e}")
    client = await get_client()
    _invalidate_cache(client)
    root_id = await resolve(client, root)
    scan = await _walk(client, root_id, root, max_depth=6 if include_subfolders else 1)

    by_parent: dict[str, list[tuple[dict[str, Any], str]]] = defaultdict(list)
    for f, p, _ in scan.entries:
        if _is_folder(f) and not include_folders:
            continue
        if name_contains and name_contains.lower() not in (f.get("name") or "").lower():
            continue
        by_parent[p.rsplit("/", 1)[0] or "/"].append((f, p))

    renames: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    for parent, items in by_parent.items():
        items.sort(key=lambda x: _natural_key(x[0].get("name") or ""))
        siblings = {(k.get("name") or "").lower() for k in scan.children.get(next((i for i, pp in scan.folder_paths.items() if pp == parent), None), [])}
        width = max(2, len(str(start + len(items) - 1)))
        planned: set[str] = set()
        for idx, (f, p) in enumerate(items):
            old = f.get("name") or ""
            folder = _is_folder(f)
            stem, ext = (old, "") if folder else _split_ext(old)
            if mode == "clean":
                new = clean_name(old, folder)
            elif mode == "replace":
                new = stem.replace(find or "", replace_with) + ext
            elif mode == "regex":
                new = rx.sub(replace_with, stem) + ext
            else:
                try:
                    new = (template or "").format(n=str(start + idx).zfill(width), name=stem, ext=ext)
                except (KeyError, IndexError, ValueError) as e:
                    raise ValueError(f"template 格式錯誤：{e}（只能用 {{n}}、{{name}}、{{ext}}）")
            new = new.strip()
            if new == old:
                continue
            if not new or "/" in new:
                skipped.append({"path": p, "reason": "新名稱是空的或含有 /"})
                continue
            nl = new.lower()
            if (nl in siblings and nl != old.lower()) or nl in planned:
                skipped.append({"path": p, "new_name": new, "reason": "會跟同資料夾的檔案撞名"})
                continue
            planned.add(nl)
            renames.append({"id": f.get("id"), "path": p, "old": old, "new": new})

    pid = _plan_id(["rename", root, renames])
    if plan_id is None or plan_id != pid:
        result = {
            "mode": "preview",
            "plan_id": pid,
            "files_to_rename": len(renames),
            "renames": [{"old": r["old"], "new": r["new"], "in": r["path"].rsplit("/", 1)[0] or "/"} for r in renames[:100]],
            "more_not_shown": max(0, len(renames) - 100),
            "skipped": skipped[:30],
            "scan_truncated": scan.truncated,
            "next_step": "把預覽給使用者看；同意後帶 plan_id 再呼叫一次就會執行。" if renames else "沒有需要改名的檔案。",
        }
        if plan_id is not None:
            result["warning"] = "plan_id 對不上（檔案在預覽之後有變動），沒有執行。這是新的預覽，請重新確認。"
        return result

    done, errors = 0, []
    for r in renames:
        try:
            await client.file_rename(r["id"], r["new"])
            done += 1
        except Exception as e:
            errors.append({"old": r["old"], "error": str(e)})
        if THROTTLE:
            await asyncio.sleep(THROTTLE / 2)
    _invalidate_cache(client)
    return {"mode": "applied", "renamed": done, "errors": errors}


@tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True, openWorldHint=True))
async def pikpak_remove_empty_folders(path: str = "/", max_depth: int = 6, plan_id: str | None = None) -> dict[str, Any]:
    """找出空資料夾（裡面什麼都沒有，或只剩空資料夾），移到垃圾桶。

    兩步驟：不帶 plan_id → 只列出會被移除的資料夾；使用者同意後帶 plan_id 再呼叫才會執行。
    只動「確定是空的」資料夾（有掃到底的），移到垃圾桶後可用 pikpak_restore 救回。
    """
    client = await get_client()
    _invalidate_cache(client)
    start = _normalize(path) if path.startswith("/") else "/"
    scan = await _walk(client, await resolve(client, path), start, _clamp(max_depth, 1, 8))
    empties = sorted(_empty_folders(scan), key=lambda x: _natural_key(x[1]))
    targets = [{"id": f.get("id"), "path": p} for f, p in empties]
    pid = _plan_id(["empty", start, targets])
    if plan_id is None or plan_id != pid:
        result = {
            "mode": "preview",
            "plan_id": pid,
            "empty_folders": len(targets),
            "folders": [t["path"] for t in targets[:200]],
            "scan_truncated": scan.truncated,
            "next_step": "給使用者看清單；同意後帶 plan_id 再呼叫一次就會移到垃圾桶。" if targets else "沒有空資料夾。",
        }
        if plan_id is not None:
            result["warning"] = "plan_id 對不上，沒有執行。這是新的預覽，請重新確認。"
        return result
    ids = [t["id"] for t in targets]
    for chunk in _chunks(ids):
        await client.delete_to_trash(chunk)
    _invalidate_cache(client)
    return {"mode": "applied", "trashed": len(ids), "ids": ids, "note": "可用 pikpak_restore 救回。"}


# ---------------------------------------------------------------------------
# WebDAV 工具：本機上傳／下載、掛載成磁碟機、播放器串流
# ---------------------------------------------------------------------------

VIDEO_AUDIO = CATEGORIES["影片"] | CATEGORIES["音樂"]


@tool(annotations=READ)
async def pikpak_status(check: bool = True) -> dict[str, Any]:
    """檢查連線設定：目前用哪種登入（個人訪問令牌／帳號密碼／WebDAV）、令牌何時到期、哪些功能能用。
    設定有問題、或工具回報缺少登入時先呼叫這個。check=true 會實際連線測試。不會回傳任何密碼或令牌。
    """
    out: dict[str, Any] = {"version": __version__}
    token = _token_setting()
    if token:
        claims = _jwt_claims(token)
        api: dict[str, Any] = {"mode": "token", "expires": _token_expiry(claims), "scope": claims.get("scope")}
    elif _password_configured():
        api = {"mode": "password"}
    else:
        api = {"mode": None}
    if api["mode"] and check:
        try:
            client = await get_client()
            await client.file_list(size=1)
            api["ok"] = True
        except Exception as e:  # noqa: BLE001
            api["ok"], api["error"] = False, str(e)
    out["api"] = api

    s = _dav_settings()
    dav: dict[str, Any] = {"configured": s is not None}
    if s:
        dav["server"] = urllib.parse.urlsplit(s[0]).netloc
        if check:
            try:
                await get_dav().stat("/")
                dav["ok"] = True
            except Exception as e:  # noqa: BLE001
                dav["ok"], dav["error"] = False, str(e)
    out["webdav"] = dav

    api_ok = bool(api["mode"]) and api.get("ok", True)
    dav_ok = dav["configured"] and dav.get("ok", True)
    out["available"] = {
        "瀏覽、搬移、複製、改名、建資料夾": api_ok or dav_ok,
        "搜尋、總覽、找重複檔、大檔案排行、整理、批次改名": api_ok,
        "空間、離線下載、分享、星號、垃圾桶": api_ok,
        "下載到電腦": api_ok or dav_ok,
        "上傳、掛載磁碟機、播放清單": dav_ok,
    }
    hints = []
    if not api["mode"]:
        hints.append("要用搜尋、整理、離線下載等功能：到 PikPak 網頁「已連接應用 → 個人訪問令牌」建立令牌，填進 PIKPAK_TOKEN。")
    elif api.get("ok") is False:
        hints.append("API 登入失敗，請看 api.error；令牌類問題請重新建立個人訪問令牌。")
    if not dav["configured"]:
        hints.append("要上傳、掛載或播放清單：在 PikPak 開啟 WebDAV，把網址與帳密填進 PIKPAK_WEBDAV_URL / USERNAME / PASSWORD。")
    elif dav.get("ok") is False:
        hints.append("WebDAV 連線失敗，請看 webdav.error，確認網址與 WebDAV 帳密。")
    if hints:
        out["next_steps"] = hints
    return out


async def _dav_transfer(op: Literal["move", "copy"], items: list[str], to_folder: str) -> int:
    if not items:
        raise ValueError("沒有指定任何檔案")
    dav = get_dav()
    dest = _require_path(to_folder, "to_folder")
    srcs = [_require_path(i, "items") for i in items]
    if "/" in srcs:
        raise ValueError("不能對根目錄本身做這個操作")
    for s in srcs:
        if dest == s or dest.startswith(s + "/"):
            raise ValueError("不能把資料夾搬進它自己")
    await dav.mkdirs(dest)
    for s in srcs:
        await getattr(dav, op)(s, _join(dest, s.rsplit("/", 1)[-1]))
    return len(srcs)


def _local_path(p: str) -> Path:
    path = Path(os.path.expandvars(p)).expanduser()
    if not path.is_absolute():
        raise ValueError(f"本機路徑請用完整路徑（例如 C:\\Users\\你\\Downloads），收到的是：{p}")
    return path


async def _dav_walk_files(dav: Dav, root: str) -> list[dict[str, Any]]:
    """遞迴列出 root 底下所有檔案（WebDAV）。"""
    out: list[dict[str, Any]] = []
    queue = deque([root])
    folders = 0
    while queue:
        folders += 1
        if folders > MAX_FOLDERS_PER_SCAN:
            raise ValueError(f"資料夾太多（超過 {MAX_FOLDERS_PER_SCAN} 個），請指定比較小的資料夾")
        for e in await dav.list(queue.popleft()):
            (queue.append(e["path"]) if _is_folder(e) else out.append(e))
    return out


@tool(annotations=WRITE)
async def pikpak_upload(local_paths: list[str], to_folder: str = "/", overwrite: bool = False) -> dict[str, Any]:
    """把電腦上的檔案或資料夾上傳到 PikPak（經由 WebDAV）。

    local_paths: 本機的完整路徑清單，可以是檔案或資料夾（資料夾會連同結構整個上傳）。
    to_folder: PikPak 的目標資料夾路徑，不存在會自動建立。
    overwrite: PikPak 已有同名檔案時是否覆蓋；預設跳過。
    """
    if not local_paths:
        raise ValueError("沒有指定要上傳的檔案")
    dav = get_dav()
    dest = _require_path(to_folder, "to_folder")
    jobs: list[tuple[Path, str]] = []
    for raw in local_paths:
        src = _local_path(raw)
        if src.is_file():
            jobs.append((src, _join(dest, src.name)))
        elif src.is_dir():
            for f in sorted(src.rglob("*")):
                if f.is_file():
                    rel = f.relative_to(src.parent).as_posix()
                    jobs.append((f, _join(dest, rel)))
        else:
            raise ValueError(f"本機找不到：{src}")
    made: set[str] = set()
    results = []
    total = 0
    for local, remote in jobs:
        parent = remote.rsplit("/", 1)[0] or "/"
        if parent not in made:
            await dav.mkdirs(parent)
            made.add(parent)
        try:
            if not overwrite and await dav.exists(remote):
                results.append({"file": remote, "ok": True, "skipped": "已存在"})
                continue
            n = await dav.upload(local, remote)
            total += n
            results.append({"file": remote, "ok": True, "size": _human_size(n)})
        except (DavError, OSError, httpx.HTTPError) as e:
            results.append({"file": remote, "ok": False, "error": str(e)})
    return {
        "uploaded": sum(r["ok"] and "skipped" not in r for r in results),
        "skipped": sum("skipped" in r for r in results),
        "failed": sum(not r["ok"] for r in results),
        "total_size": _human_size(total),
        "files": results[:200],
    }


@tool(annotations=WRITE)
async def pikpak_download(items: list[str], local_folder: str, overwrite: bool = False) -> dict[str, Any]:
    """把 PikPak 的檔案或資料夾下載到電腦上的資料夾。

    items: PikPak 路徑清單（資料夾會連同結構整個下載，需要 WebDAV）。
    local_folder: 電腦上的完整資料夾路徑，例如 C:\\Users\\你\\Downloads。
    overwrite: 本機已有同名檔案時是否覆蓋；預設跳過。
    有設定 WebDAV 就走 WebDAV；沒有的話用 PikPak API 的下載連結（只能下載單一檔案，不能下載資料夾）。
    """
    if not items:
        raise ValueError("沒有指定要下載的檔案")
    target = _local_path(local_folder)
    target.mkdir(parents=True, exist_ok=True)
    jobs: list[tuple[str, Path]] = []  # (PikPak 路徑或 id, 本機檔案)
    dav = get_dav() if _dav_settings() else None
    for item in items:
        if dav is None:
            jobs.append((item, Path()))  # 稍後用 API 取得檔名
            continue
        src = _require_path(item, "items")
        info = await dav.stat(src)
        if _is_folder(info):
            base = src.rsplit("/", 1)[0]
            for f in await _dav_walk_files(dav, src):
                rel = f["path"][len(base):].lstrip("/")
                jobs.append((f["path"], target.joinpath(*rel.split("/"))))
        else:
            jobs.append((src, target / info["name"]))
    results = []
    total = 0
    for remote, local in jobs:
        try:
            if dav is not None:
                if local.exists() and not overwrite:
                    results.append({"file": str(local), "ok": True, "skipped": "本機已存在"})
                    continue
                n = await dav.download(remote, local)
            else:
                n, local, skipped = await _api_download(remote, target, overwrite)
                if skipped:
                    results.append({"file": str(local), "ok": True, "skipped": "本機已存在"})
                    continue
            total += n
            results.append({"file": str(local), "ok": True, "size": _human_size(n)})
        except (DavError, OSError, httpx.HTTPError, ValueError, RuntimeError, PikpakException) as e:
            results.append({"file": str(local) if str(local) != "." else remote, "ok": False, "error": str(e)})
    return {
        "downloaded": sum(r["ok"] and "skipped" not in r for r in results),
        "skipped": sum("skipped" in r for r in results),
        "failed": sum(not r["ok"] for r in results),
        "total_size": _human_size(total),
        "local_folder": str(target),
        "via": "webdav" if dav else "api",
        "files": results[:200],
    }


async def _api_download(item: str, target: Path, overwrite: bool) -> tuple[int, Path, bool]:
    client = await get_client()
    fid = await resolve(client, item)
    if fid is None:
        raise ValueError("請指定一個檔案，不是根目錄")
    info = await client.get_download_url(fid)
    if _is_folder(info):
        raise _dav_missing()
    name = info.get("name") or fid
    local = target / name
    if local.exists() and not overwrite:
        return 0, local, True
    url = info.get("web_content_link")
    if not url:
        raise RuntimeError("PikPak 沒有回傳下載連結")
    tmp = local.with_name(local.name + ".part")
    n = 0
    async with httpx.AsyncClient(timeout=httpx.Timeout(60, read=300), follow_redirects=True) as http:
        async with http.stream("GET", url) as r:
            r.raise_for_status()
            with open(tmp, "wb") as fh:
                async for chunk in r.aiter_bytes(CHUNK):
                    fh.write(chunk)
                    n += len(chunk)
    os.replace(tmp, local)
    return n, local, False


def _cred_url(dav: Dav, path: str) -> str:
    """帶帳密的網址，只寫進本機檔案，不回傳給對話。"""
    s = _dav_settings()
    assert s is not None
    parts = urllib.parse.urlsplit(dav.url(path))
    auth = urllib.parse.quote(s[1], safe="") + ":" + urllib.parse.quote(s[2], safe="")
    return urllib.parse.urlunsplit((parts.scheme, f"{auth}@{parts.netloc}", parts.path, parts.query, ""))


@tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=True))
async def pikpak_mount(
    method: Literal["windows", "rclone"] = "windows",
    drive_letter: str = "P",
    execute: bool = False,
) -> dict[str, Any]:
    """把 PikPak 掛載成電腦上的磁碟機（經由 WebDAV）。

    method: windows（用 Windows 內建的 net use，免安裝）或 rclone（需要先安裝 rclone，Windows 另需 WinFsp；
      速度和穩定性較好，也沒有 Windows 內建 50 MB 單檔上限）。
    drive_letter: 磁碟機代號，預設 P。
    execute: false 只回傳指令讓使用者自己執行；true 直接在這台電腦上執行（請先取得使用者同意）。
      rclone 模式的 execute 只會建立 rclone 設定，掛載指令會一直執行，要使用者自己在終端機開。
    回傳內容不會包含密碼。
    """
    s = _dav_settings()
    if s is None:
        raise _dav_missing()
    url, user, pw = s
    letter = drive_letter.strip().rstrip(":").upper()
    if not re.fullmatch(r"[D-Z]", letter):
        raise ValueError("磁碟機代號請用 D 到 Z 之間的一個英文字母")
    out: dict[str, Any] = {"method": method, "drive": f"{letter}:"}
    if method == "windows":
        shown = f'net use {letter}: "{url}" /user:"{user}" "<WebDAV密碼>" /persistent:yes'
        out.update({
            "command": shown,
            "unmount_command": f"net use {letter}: /delete",
            "notes": [
                "Windows 內建 WebDAV 預設單檔上限約 50 MB，超過的檔案會讀不到；大檔案請改用 rclone。",
                "若出現「系統錯誤 67」，請確認 WebClient 服務已啟動（services.msc → WebClient → 啟動）。",
                "網址若是 http:// 而不是 https://，Windows 預設會拒絕基本驗證，建議改用 rclone。",
            ],
        })
        if execute:
            if os.name != "nt":
                raise ValueError("windows 模式只能在 Windows 上執行，請改用 method=rclone")
            r = subprocess.run(
                ["net", "use", f"{letter}:", url, f"/user:{user}", pw, "/persistent:yes"],
                capture_output=True, timeout=120,
            )
            msg = (r.stdout + r.stderr).decode(errors="replace").replace(pw, "***")
            out.update({"executed": True, "ok": r.returncode == 0, "output": msg.strip()[:1000]})
    else:
        mount = f"rclone mount pikpak: {letter}: --vfs-cache-mode full" if os.name == "nt" else "rclone mount pikpak: ~/PikPak --vfs-cache-mode full"
        out.update({
            "config_command": f'rclone config create pikpak webdav url="{url}" vendor=other user="{user}" pass="<WebDAV密碼>"',
            "mount_command": mount,
            "notes": [
                "rclone config create 會自動把密碼加密後存起來。",
                "Windows 要先安裝 WinFsp（https://winfsp.dev）才能 rclone mount。",
                "mount 指令會一直執行，關掉視窗就會卸載；也可以用 rclone copy / rclone sync 不掛載直接同步。",
            ],
        })
        if execute:
            exe = shutil.which("rclone")
            if not exe:
                raise RuntimeError("找不到 rclone，請先安裝（Windows 可用：winget install Rclone.Rclone）")
            r = subprocess.run(
                [exe, "config", "create", "pikpak", "webdav", f"url={url}", "vendor=other", f"user={user}", f"pass={pw}"],
                capture_output=True, timeout=60,
            )
            msg = (r.stdout + r.stderr).decode(errors="replace").replace(pw, "***")
            out.update({"executed": True, "ok": r.returncode == 0, "output": msg.strip()[:1000]})
    return out


@tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=True))
async def pikpak_stream(
    path: str,
    save_playlist: str | None = None,
    open_player: bool = False,
) -> dict[str, Any]:
    """取得影片／音樂的串流網址，給 PotPlayer、VLC、Infuse、nPlayer 等播放器使用。

    path: PikPak 上的影片檔或資料夾路徑（資料夾會列出裡面所有影音檔，依名稱排序）。
    save_playlist: 電腦上的 .m3u 完整路徑；會把帶登入資訊的 WebDAV 網址寫進這個播放清單，
      用播放器打開就能直接播，不用另外輸入帳密（檔案裡含 WebDAV 密碼，請勿分享）。
    open_player: true 時用系統預設程式打開 save_playlist（需同時指定 save_playlist）。
    回傳的網址不含密碼；播放器詢問帳密時填 WebDAV 帳密。沒設定 WebDAV 時改用 PikPak API 的臨時直連。
    """
    if not _dav_settings():
        if save_playlist or open_player:
            raise _dav_missing()
        r = await pikpak_download_link(path)
        return {"via": "api", "note": "這些是臨時直連網址，幾小時後失效；設定 WebDAV 可得到固定網址。", **r}
    dav = get_dav()
    norm = _require_path(path)
    info = await dav.stat(norm) if norm != "/" else {"kind": "drive#folder"}
    if _is_folder(info):
        files = [e for e in await dav.list(norm) if not _is_folder(e) and _ext(e["name"]) in VIDEO_AUDIO]
        files.sort(key=lambda e: _natural_key(e["name"]))
        if not files:
            raise ValueError(f"{norm} 裡沒有影片或音樂檔")
    else:
        files = [info]
    items = [{"name": f["name"], "size": _human_size(f["size"]), "url": dav.url(f["path"])} for f in files]
    out: dict[str, Any] = {"via": "webdav", "login_user": dav.user, "count": len(items), "items": items[:200]}
    if save_playlist:
        pl = _local_path(save_playlist)
        if pl.suffix.lower() not in (".m3u", ".m3u8"):
            pl = pl.with_suffix(".m3u")
        pl.parent.mkdir(parents=True, exist_ok=True)
        lines = ["#EXTM3U"]
        for f in files:
            lines += [f"#EXTINF:-1,{f['name']}", _cred_url(dav, f["path"])]
        pl.write_text("\n".join(lines) + "\n", encoding="utf-8")
        out["playlist"] = str(pl)
        out["playlist_note"] = "播放清單裡含 WebDAV 密碼，只留在自己電腦上，不要分享。"
        if open_player:
            if os.name == "nt":
                os.startfile(str(pl))  # type: ignore[attr-defined]
            else:
                subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(pl)])
            out["opened"] = True
    elif open_player:
        raise ValueError("open_player 需要同時指定 save_playlist")
    return out


# ---------------------------------------------------------------------------
# Prompts（在支援的用戶端裡可以當成快捷指令用）
# ---------------------------------------------------------------------------


@mcp.prompt(title="整理 PikPak 資料夾")
def organize_folder(path: str = "/") -> str:
    """一步步整理一個 PikPak 資料夾。"""
    return (
        f"請幫我整理 PikPak 的「{path}」。\n"
        "1. 先用 pikpak_folder_overview 看整體狀況，用幾句話告訴我裡面有什麼、哪裡最亂、哪裡最佔空間。\n"
        "2. 用 pikpak_find_duplicates 找重複檔，列出可以省下多少空間（先不要刪）。\n"
        "3. 用 pikpak_batch_rename（mode=clean）預覽要清掉廣告的檔名。\n"
        "4. 用 pikpak_organize 預覽依類型歸檔的結果。\n"
        "5. 用 pikpak_remove_empty_folders 預覽空資料夾。\n"
        "把以上預覽整理成一份清單給我，每一項等我說可以再執行；刪除類的動作一定要等我明確同意。"
    )


@mcp.prompt(title="清理 PikPak 空間")
def free_up_space(target_gb: float = 0) -> str:
    """找出最能省空間的地方。"""
    goal = f"目標是空出大約 {target_gb} GB。" if target_gb else ""
    return (
        f"我的 PikPak 空間不太夠。{goal}\n"
        "請用 pikpak_quota 看用量，再用 pikpak_find_duplicates 和 pikpak_largest_files 找出最佔空間的東西，"
        "依「刪了最不可惜、省最多」排序給我建議。不要直接刪，列出來讓我勾選。"
    )


def main() -> None:
    mcp.run("stdio")


if __name__ == "__main__":
    main()
