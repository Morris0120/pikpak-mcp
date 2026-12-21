<div align="center">

# 🗂️ pikpak-mcp

**讓 Claude 幫你管理、整理 PikPak 雲端硬碟**

用聊天的方式瀏覽、搜尋、離線下載，一句話就能把亂成一團的資料夾整理乾淨。

**繁體中文** ｜ [English](README.en.md) ｜ [简体中文](README.zh-CN.md)

[![test](https://github.com/Morris0120/pikpak-mcp/actions/workflows/test.yml/badge.svg)](https://github.com/Morris0120/pikpak-mcp/actions/workflows/test.yml)
[![License: GPL-3.0](https://img.shields.io/badge/License-GPL--3.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![MCP](https://img.shields.io/badge/MCP-server-8A2BE2)](https://modelcontextprotocol.io)
[![GitHub stars](https://img.shields.io/github/stars/Morris0120/pikpak-mcp?style=social)](https://github.com/Morris0120/pikpak-mcp/stargazers)

</div>

---

## 💡 這是什麼？

**pikpak-mcp** 是一個 [MCP（Model Context Protocol）](https://modelcontextprotocol.io) server，讓 Claude 等 AI 助理可以直接操作你的 [PikPak](https://mypikpak.com) 雲端硬碟。

裝好之後，就不用再一個一個點開資料夾、手動改檔名、拖檔案。直接跟 Claude 說「幫我把下載資料夾依類型整理好」，它會先列出打算怎麼做，你同意後才會動手。

---

## 🎬 使用場景

以下這些情況，你應該會用得到：

### 📥 下載資料夾亂成一團
PikPak 離線下載用久了，根目錄或「My Pack」裡塞滿影片、字幕、壓縮檔、種子，找東西要滑很久。
> 「幫我看看 /下載 裡有什麼，然後依類型分資料夾整理，先給我看會怎麼搬。」

### 🏷️ 檔名都是網站廣告
下載來的檔案常常叫做 `【高清影視之家發布 www.xxx.com】沙丘2.2024.1080p.mkv`，又長又難找。
> 「把 /電影 裡所有檔名的網站廣告都清掉。」

### 💾 空間快滿了
不知道是哪些東西在佔空間，也不確定有沒有重複下載。
> 「我的空間快滿了，幫我找出重複的檔案和最大的檔案，看可以省多少。」

### 🧲 一次丟很多磁力連結
追番、追劇、下載課程時，一次有十幾個連結要加。
> 「把這些磁力連結都丟到 /動畫/2026冬番，然後告訴我哪些失敗了。」

### 📺 影集要重新編號
一季的檔名格式不一致，播放器排序亂掉。
> 「把 /葬送的芙莉蓮 的影片依序改名成 S01E01、S01E02⋯⋯」

### 🔗 朋友傳來分享連結
想先看看裡面有什麼，再挑幾個轉存。
> 「這個連結裡有什麼？https://mypikpak.com/s/xxxx 幫我轉存第二個檔案。」

### 🔍 忘記檔案放哪
> 「幫我找熱力學的講義 PDF。」

---

## ⏰ 什麼時候需要它？

| 如果你⋯⋯ | pikpak-mcp 能幫你 |
|---|---|
| 常用 PikPak 離線下載，檔案越堆越多 | 一句話自動依類型、副檔名或月份歸檔 |
| 受不了檔名裡的廣告和網址 | 批次清理檔名，保留字幕組標籤 |
| 空間常常不夠用 | 找出重複檔、大檔案、空資料夾 |
| 手機或電腦不方便一直開 PikPak | 在 Claude 裡用聊天的方式完成所有操作 |
| 想把雲端整理工作自動化 | 搭配 Claude 的排程任務定期整理 |
| 本來就在用 Claude Desktop 或 Claude Code | 加一段設定就能用，不用另外學新工具 |

如果你只是偶爾上傳一兩個檔案，可能不太需要它。但只要你的 PikPak 開始讓你覺得「好亂、找不到、空間不夠」，就是用它的時候了。

---

## ✨ 功能

### 🧹 整理資料（重點功能）
- **資料夾健檢**：總檔案數與大小、各類型佔比、最大的檔案、最佔空間的子資料夾、最近新增的檔案、空資料夾數量
- **自動歸檔**：依類型（影片、音樂、圖片、文件、電子書、字幕、壓縮檔、安裝檔、種子）、副檔名或上傳年月分進資料夾
- **批次改名**：清除廣告網址、文字取代、正規表示式、依序編號（如 `S01E{n}{ext}`）
- **找重複檔**：用檔案雜湊比對最準確，並標出建議保留哪一份、可省多少空間
- **清除空資料夾**：連「只剩空資料夾的資料夾」也找得出來

### 📂 瀏覽與搜尋
- 列出資料夾（依名稱、大小、時間排序）、檔案詳細資訊（含影片解析度）
- 多關鍵字＋類型遞迴搜尋、星號清單、最近動態、空間與會員資訊

### 🧲 離線下載
- 一次加入多個磁力、http(s)、ed2k 連結並指定資料夾（不存在會自動建立）
- 查看下載中、失敗、已完成的任務，並可重試失敗的任務

### 📁 檔案操作與分享
- 建立（可一次多層）、搬移、複製、改名、移到垃圾桶、從垃圾桶救回
- 取得直接下載連結與串流連結、建立分享連結（可加提取碼和期限）
- 預覽別人的分享連結、轉存到自己的雲端

### 🌐 WebDAV（v1.1 新增）
- **本機上傳／下載**：把電腦上的檔案或整個資料夾傳上 PikPak，或把 PikPak 的東西下載回電腦
- **一鍵掛載成磁碟機**：用 Windows 內建 `net use` 或 rclone 把 PikPak 變成 `P:`
- **播放器串流**：產生 PotPlayer／VLC／Infuse 可用的固定網址，或直接存成 `.m3u` 播放清單打開
- **只用 WebDAV 帳密也能用**：不想把主帳號密碼交給 MCP，可以只填 WebDAV 帳密，瀏覽、建立資料夾、搬移、複製、改名都會改走 WebDAV（空間、離線下載、分享、搜尋等功能仍需要主帳號）

<details>
<summary><b>📋 完整工具清單（30 個）</b></summary>

| 分類 | 工具 | 說明 |
|---|---|---|
| 瀏覽 | `pikpak_list` | 列出資料夾，可排序、篩選 |
| | `pikpak_file_info` | 檔案詳細資訊 |
| | `pikpak_search` | 關鍵字＋類型遞迴搜尋 |
| | `pikpak_starred` / `pikpak_star` | 星號清單／加或取消星號 |
| | `pikpak_recent` | 最近動態 |
| | `pikpak_quota` | 空間、會員、流量 |
| 健檢 | `pikpak_folder_overview` | 資料夾總覽 |
| | `pikpak_largest_files` | 大檔案排行 |
| | `pikpak_find_duplicates` | 找重複檔 |
| 整理 | `pikpak_organize` | 自動歸檔（先預覽再執行） |
| | `pikpak_batch_rename` | 批次改名（先預覽再執行） |
| | `pikpak_remove_empty_folders` | 清除空資料夾（先預覽再執行） |
| 離線下載 | `pikpak_offline_download` | 新增任務（可多個） |
| | `pikpak_offline_tasks` / `pikpak_retry_task` | 查看／重試任務 |
| 檔案 | `pikpak_create_folder` `pikpak_move` `pikpak_copy` `pikpak_rename` | 建立、搬移、複製、改名 |
| | `pikpak_trash` / `pikpak_restore` | 移到垃圾桶／救回 |
| 分享 | `pikpak_download_link` | 下載與串流連結 |
| | `pikpak_share` | 建立分享 |
| | `pikpak_share_preview` / `pikpak_save_share` | 預覽、轉存別人的分享 |
| WebDAV | `pikpak_upload` / `pikpak_download` | 電腦 ⇄ PikPak 上傳下載（可整個資料夾） |
| | `pikpak_mount` | 掛載成磁碟機（net use / rclone） |
| | `pikpak_stream` | 播放器串流網址、`.m3u` 播放清單 |

另外附兩個 prompt（支援的用戶端可以當快捷指令）：**整理 PikPak 資料夾**、**清理 PikPak 空間**。
</details>

---

## 🛡️ 安全設計

把雲端硬碟交給 AI 操作，安全最重要：

- **大量變更一律先預覽**：歸檔、批次改名、清空資料夾第一次只會回傳預覽和一組 `plan_id`，你同意後才會執行。預覽之後如果檔案有變動，`plan_id` 會對不上，就拒絕執行。
- **不提供永久刪除**：只會移到垃圾桶，都可以救回。也沒有清空垃圾桶的功能。
- **不會撞名覆蓋**：目的地已有同名檔案就跳過，並在預覽中列出。
- **不存密碼**：只快取登入 token（`~/.pikpak-mcp/session.json`，權限 600），也能避免頻繁登入觸發風控。
- **限流保護**：掃描之間會自動間隔，批次操作每次最多 100 個。
- **刪除和分享類工具會標記為 destructive**，Claude 會先問過你才執行。
- **WebDAV 密碼不會出現在對話裡**：掛載與串流工具回傳的指令和網址都把密碼遮掉；只有你指定存到本機的 `.m3u` 播放清單會含密碼。WebDAV 模式同樣不提供刪除。

---

## 🚀 安裝與設定（約 3 分鐘）

### 1. 安裝 uv

[uv](https://docs.astral.sh/uv/) 會自動處理 Python 和相依套件：

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
```
```powershell
# Windows（PowerShell）
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2. 加到 Claude 桌面 App

打開設定檔（Claude 桌面 App →「設定」→「開發者」→「編輯設定」）：

- Windows：`%APPDATA%\Claude\claude_desktop_config.json`
- macOS：`~/Library/Application Support/Claude/claude_desktop_config.json`

加入以下內容。如果已經有其他 server，把 `"pikpak": {...}` 加在 `mcpServers` 裡的同一層就好：

```json
{
  "mcpServers": {
    "pikpak": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Morris0120/pikpak-mcp", "pikpak-mcp"],
      "env": {
        "PIKPAK_USERNAME": "你的 PikPak 帳號（email 或手機）",
        "PIKPAK_PASSWORD": "你的 PikPak 密碼"
      }
    }
  }
}
```

#### （選用）加上 WebDAV

在 PikPak App 裡開啟 WebDAV，把頁面上的**伺服器網址、帳號、密碼**填進同一個 `env`：

```json
"env": {
  "PIKPAK_USERNAME": "你的 PikPak 帳號",
  "PIKPAK_PASSWORD": "你的 PikPak 密碼",
  "PIKPAK_WEBDAV_URL": "PikPak App 顯示的 WebDAV 網址",
  "PIKPAK_WEBDAV_USERNAME": "WebDAV 帳號",
  "PIKPAK_WEBDAV_PASSWORD": "WebDAV 密碼"
}
```

- 兩組都填：一般功能走 API，上傳／下載／掛載／串流走 WebDAV。
- 只填 WebDAV 三個：不需要主帳號密碼，瀏覽和搬移類功能改走 WebDAV。
- 只填主帳號：跟以前一樣；`pikpak_download` 仍可下載單一檔案（用 API 的下載連結）。

### 3. 重開 Claude

**完全關閉**再重新打開 Claude 桌面 App，在對話框的工具選單看到 `pikpak` 就成功了。試著說：「我的 PikPak 還剩多少空間？」

<details>
<summary><b>使用 Claude Code</b></summary>

```bash
claude mcp add pikpak \
  -e PIKPAK_USERNAME=你的帳號 -e PIKPAK_PASSWORD=你的密碼 \
  -- uvx --from git+https://github.com/Morris0120/pikpak-mcp pikpak-mcp
```
</details>

<details>
<summary><b>不用 uv、改用本機資料夾或 pip</b></summary>

先 `git clone https://github.com/Morris0120/pikpak-mcp`，然後：

```json
"pikpak": {
  "command": "uv",
  "args": ["run", "--directory", "C:\\path\\to\\pikpak-mcp", "pikpak_mcp.py"],
  "env": { "PIKPAK_USERNAME": "...", "PIKPAK_PASSWORD": "..." }
}
```

或是 `pip install git+https://github.com/Morris0120/pikpak-mcp`，再把 `command` 設成 `pikpak-mcp`（找不到的話填完整路徑）。
</details>

### 環境變數

| 變數 | 必填 | 說明 |
|---|:---:|---|
| `PIKPAK_USERNAME` | ✅* | PikPak 帳號（email、手機或使用者名稱） |
| `PIKPAK_PASSWORD` | ✅* | PikPak 密碼 |
| `PIKPAK_WEBDAV_URL` | | PikPak App WebDAV 頁面上的伺服器網址 |
| `PIKPAK_WEBDAV_USERNAME` | | WebDAV 帳號（沒填就用 `PIKPAK_USERNAME`） |
| `PIKPAK_WEBDAV_PASSWORD` | | WebDAV 密碼 |

\* 主帳號和 WebDAV 至少要設定一組。
| `PIKPAK_PROXY` | | 代理，如 `http://127.0.0.1:7890`、`socks5://127.0.0.1:1080` |
| `PIKPAK_SESSION_FILE` | | token 快取位置，預設 `~/.pikpak-mcp/session.json` |
| `PIKPAK_THROTTLE` | | 掃描間隔秒數，預設 `0.15`，被限流時可調高 |
| `PIKPAK_MAX_FOLDERS` | | 單次掃描最多幾個資料夾，預設 `500` |
| `PIKPAK_LOG_LEVEL` | | `DEBUG` / `INFO` / `WARNING`（預設） |

---

## 💬 對話範例

> **你**：/下載 好亂，幫我整理一下
>
> **Claude**：我先看了一下，/下載 裡有 342 個檔案、共 186 GB，其中影片佔 92%。最佔空間的是「舊的」資料夾（48 GB），另外找到 6 組重複檔，可以省 21 GB。
>
> 依類型歸檔的話，會這樣搬：
> - 影片 → /下載/影片（214 個）
> - 字幕 → /下載/字幕（63 個）
> - 壓縮檔 → /下載/壓縮檔（18 個）
> - ⋯⋯
>
> 有 2 個檔案因為目的地已有同名檔案，所以會跳過。要照這樣執行嗎？
>
> **你**：好
>
> **Claude**：完成，已搬移 340 個檔案。要不要順便把檔名裡的網站廣告清掉？

---

## 🗃️ 歸檔規則

| 資料夾 | 副檔名 |
|---|---|
| 影片 | mp4 mkv avi mov wmv flv webm m4v ts m2ts rmvb rm mpg mpeg 3gp vob |
| 音樂 | mp3 flac wav aac m4a ogg wma ape opus alac dsf dff |
| 圖片 | jpg jpeg png gif webp bmp heic heif tif tiff svg raw cr2 cr3 nef arw dng psd |
| 文件 | pdf doc docx xls xlsx ppt pptx txt md csv odt ods odp rtf pages numbers key |
| 電子書 | epub mobi azw azw3 djvu fb2 cbz cbr |
| 字幕 | srt ass ssa vtt sub idx sup |
| 壓縮檔 | zip rar 7z tar gz tgz bz2 xz zst iso img |
| 安裝檔 | exe msi dmg pkg apk ipa deb rpm appimage xapk |
| 種子 | torrent |
| 其他 | 以上都不是 |

檔名清理（`clean` 模式）會移除含網址或推廣字樣的括號標籤（如 `【www.xxx.com】`、`[電影天堂…]`）、開頭結尾的網址和 `@帳號`，並整理多餘的空白與點。字幕組標籤（如 `[SubsPlease]`）和 `(1080p)` 這類資訊則會保留。

---

## ❓ 常見問題

<details>
<summary><b>出現 <code>spawn uvx ENOENT</code>？</b></summary>

代表 Claude 找不到 uvx。在終端機執行 `where uvx`（Windows）或 `which uvx`（macOS／Linux），把查到的完整路徑填進 `command`。
</details>

<details>
<summary><b>登入失敗或要求驗證碼？</b></summary>

先確認帳號密碼正確，並且能在網頁版登入。如果是因為短時間內操作太頻繁被 PikPak 風控，請等一陣子，並把 `PIKPAK_THROTTLE` 調高（例如 `0.5`）。在部分地區連線不穩時，可以設定 `PIKPAK_PROXY`。
</details>

<details>
<summary><b>我的密碼安全嗎？</b></summary>

密碼只存在你自己電腦的 Claude 設定檔裡，pikpak-mcp 本身不會把它寫到任何地方，也不會傳給 PikPak 以外的伺服器。請不要把設定檔分享給別人。
</details>

<details>
<summary><b>可以用在 Claude 以外的工具嗎？</b></summary>

可以。任何支援 MCP stdio 的用戶端（Cursor、Cline、Continue 等）都能用，設定方式大同小異。
</details>

---

## ⚠️ 注意事項

- 本專案使用社群維護的非官方 [PikPakAPI](https://github.com/Quan666/PikPakAPI)，**與 PikPak 官方無關**。PikPak 改版時可能暫時失效。
- 請遵守 PikPak 服務條款與當地法律，只下載、分享你有權使用的內容。
- 分享連結一旦建立，拿到連結的人就能看到檔案。

---

## 🤝 歡迎一起使用、一起改進

如果你也是 PikPak 使用者，歡迎直接裝起來試試看！

- 🐛 遇到問題或有功能建議，歡迎開 [Issue](https://github.com/Morris0120/pikpak-mcp/issues)
- 🔧 想自己改，歡迎發 Pull Request：

```bash
git clone https://github.com/Morris0120/pikpak-mcp
cd pikpak-mcp
pip install -e ".[dev]"
pytest -q   # 測試用模擬的雲端硬碟，不需要真的帳號
```

- 📣 覺得好用的話，分享給同樣被 PikPak 檔案淹沒的朋友吧！

---

<div align="center">

## ⭐ 如果這個專案對你有幫助，請幫忙按顆星星！

你的星星是我持續維護和加新功能最大的動力 🙏

[![Star History Chart](https://api.star-history.com/svg?repos=Morris0120/pikpak-mcp&type=Date)](https://star-history.com/#Morris0120/pikpak-mcp&Date)

授權：[GPL-3.0](LICENSE)（因相依的 PikPakAPI 採用 GPL-3.0）

</div>
