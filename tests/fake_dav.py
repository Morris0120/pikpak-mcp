"""記憶體裡的假 WebDAV 伺服器，給 httpx.MockTransport 用。"""
import base64
import urllib.parse
from email.utils import format_datetime
from datetime import datetime, timezone
from xml.sax.saxutils import escape

import httpx


class FakeDav:
    def __init__(self, prefix="/dav", user="u", password="p"):
        self.prefix = prefix
        self.auth = "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode()
        self.dirs = {"/"}
        self.files: dict[str, bytes] = {}
        self.requests: list[tuple[str, str]] = []

    # ---- 準備資料 ----
    def add(self, path, data=b"x", folder=False):
        parts = path.strip("/").split("/")
        for i in range(1, len(parts) + (1 if folder else 0)):
            self.dirs.add("/" + "/".join(parts[:i]))
        if not folder:
            self.files[path] = data

    def transport(self):
        return httpx.MockTransport(self.handle)

    # ---- 伺服器 ----
    def _path(self, url):
        p = urllib.parse.unquote(urllib.parse.urlsplit(str(url)).path)
        assert p.startswith(self.prefix), p
        p = p[len(self.prefix):] or "/"
        return "/" + p.strip("/") if p != "/" else "/"

    def _parent(self, p):
        return p.rsplit("/", 1)[0] or "/"

    def _entry(self, p):
        href = urllib.parse.quote(self.prefix + p + ("/" if p in self.dirs and p != "/" else ""))
        mod = format_datetime(datetime(2026, 1, 2, tzinfo=timezone.utc), usegmt=True)
        if p in self.dirs:
            prop = "<d:resourcetype><d:collection/></d:resourcetype>"
        else:
            prop = f"<d:resourcetype/><d:getcontentlength>{len(self.files[p])}</d:getcontentlength>"
        return (f"<d:response><d:href>{escape(href)}</d:href><d:propstat><d:prop>{prop}"
                f"<d:getlastmodified>{mod}</d:getlastmodified></d:prop>"
                "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>")

    def _children(self, p):
        allp = list(self.dirs) + list(self.files)
        return sorted(x for x in allp if x != "/" and self._parent(x) == p)

    def _exists(self, p):
        return p in self.dirs or p in self.files

    def _tree(self, p):
        return [x for x in list(self.dirs) + list(self.files) if x == p or x.startswith(p.rstrip("/") + "/")]

    async def handle(self, req: httpx.Request) -> httpx.Response:
        if req.headers.get("authorization") != self.auth:
            return httpx.Response(401)
        p = self._path(req.url)
        self.requests.append((req.method, p))
        m = req.method
        if m == "PROPFIND":
            if not self._exists(p):
                return httpx.Response(404)
            items = [p] + (self._children(p) if req.headers.get("depth") == "1" and p in self.dirs else [])
            body = '<?xml version="1.0"?><d:multistatus xmlns:d="DAV:">' + "".join(self._entry(x) for x in items) + "</d:multistatus>"
            return httpx.Response(207, content=body.encode())
        if m == "MKCOL":
            if self._exists(p):
                return httpx.Response(405)
            if self._parent(p) not in self.dirs:
                return httpx.Response(409)
            self.dirs.add(p)
            return httpx.Response(201)
        if m == "GET":
            if p not in self.files:
                return httpx.Response(404)
            return httpx.Response(200, content=self.files[p])
        if m == "PUT":
            if self._parent(p) not in self.dirs:
                return httpx.Response(409)
            self.files[p] = await req.aread()
            return httpx.Response(201)
        if m in ("MOVE", "COPY"):
            if not self._exists(p):
                return httpx.Response(404)
            dst = self._path(req.headers["destination"])
            if self._exists(dst) and req.headers.get("overwrite") == "F":
                return httpx.Response(412)
            if self._parent(dst) not in self.dirs:
                return httpx.Response(409)
            for x in self._tree(p):
                nx = dst + x[len(p):]
                if x in self.dirs:
                    self.dirs.add(nx)
                else:
                    self.files[nx] = self.files[x]
            if m == "MOVE":
                for x in self._tree(p):
                    self.dirs.discard(x)
                    self.files.pop(x, None)
            return httpx.Response(201)
        return httpx.Response(405)
