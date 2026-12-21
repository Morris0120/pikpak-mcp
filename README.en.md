<div align="center">

# 🗂️ pikpak-mcp

**Let Claude manage and organize your PikPak cloud drive**

Browse, search and add offline downloads just by chatting, and tidy up a messy drive in one sentence.

[繁體中文](README.md) ｜ **English** ｜ [简体中文](README.zh-CN.md)

[![test](https://github.com/Morris0120/pikpak-mcp/actions/workflows/test.yml/badge.svg)](https://github.com/Morris0120/pikpak-mcp/actions/workflows/test.yml)
[![License: GPL-3.0](https://img.shields.io/badge/License-GPL--3.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![MCP](https://img.shields.io/badge/MCP-server-8A2BE2)](https://modelcontextprotocol.io)
[![GitHub stars](https://img.shields.io/github/stars/Morris0120/pikpak-mcp?style=social)](https://github.com/Morris0120/pikpak-mcp/stargazers)

</div>

---

## 💡 What is this?

**pikpak-mcp** is an [MCP (Model Context Protocol)](https://modelcontextprotocol.io) server that lets AI assistants such as Claude work directly with your [PikPak](https://mypikpak.com) cloud drive.

Once it's installed, you don't have to click through folders, rename files one by one or drag things around. Just tell Claude "sort my Downloads folder by file type". It shows you the plan first and only makes changes after you say yes.

---

## 🎬 Use cases

You'll probably find it useful if any of these sound familiar:

### 📥 Your downloads folder is a mess
After a while, PikPak offline downloads fill the root or "My Pack" with videos, subtitles, archives and torrents, and finding anything takes forever.
> "Show me what's in /Downloads and sort it into folders by type. Preview the moves first."

### 🏷️ Filenames full of site ads
Downloaded files often look like `[www.some-site.com] Dune.Part.Two.2024.1080p.mkv`.
> "Strip the website tags from every filename in /Movies."

### 💾 Running out of space
You don't know what's taking up space, or whether you downloaded the same thing twice.
> "I'm almost out of space. Find duplicates and the biggest files and tell me how much I can free up."

### 🧲 Lots of magnet links at once
When following a season, a series or a course, you often have a dozen links to add.
> "Add all these magnet links to /Anime/Winter-2026 and tell me which ones failed."

### 📺 Episodes need renumbering
The filenames in a season are inconsistent, so your player sorts them wrong.
> "Rename the videos in /Frieren to S01E01, S01E02, … in order."

### 🔗 A friend sent you a share link
You want to see what's inside before saving a few files.
> "What's in https://mypikpak.com/s/xxxx? Save the second file to my drive."

### 🔍 You forgot where a file is
> "Find my thermodynamics lecture notes PDF."

---

## ⏰ When do you need it?

| If you… | pikpak-mcp helps you |
|---|---|
| Use PikPak offline downloads a lot and files keep piling up | Sort everything by type, extension or month in one sentence |
| Hate ads and URLs in filenames | Batch-clean filenames while keeping release-group tags |
| Are always short on space | Find duplicates, large files and empty folders |
| Don't want to keep the PikPak app or site open | Do everything by chatting with Claude |
| Want cloud housekeeping on autopilot | Combine it with Claude's scheduled tasks |
| Already use Claude Desktop or Claude Code | Add one config block, with no new tool to learn |

If you only upload a file now and then, you may not need it. Once your PikPak starts to feel messy, hard to search or out of space, it's time to try it.

---

## ✨ Features

### 🧹 Organizing (the main feature)
- **Folder health check**: total files and size, share by type, largest files, biggest subfolders, recently added files and empty folder count
- **Auto-sort**: into folders by type (video, music, images, documents, ebooks, subtitles, archives, installers, torrents), extension or upload month
- **Batch rename**: strip ad URLs, plain find and replace, regex, or sequential numbering (e.g. `S01E{n}{ext}`)
- **Duplicate finder**: matches by file hash (most accurate), suggests which copy to keep and shows how much space you'd free
- **Empty folder cleanup**: also catches folders that only contain empty folders

### 📂 Browse and search
- List folders sorted by name, size or date, and view file details (including video resolution)
- Recursive search by several keywords plus file type, starred items, recent activity, storage and membership info

### 🧲 Offline downloads
- Add several magnet, http(s) or ed2k links at once to a chosen folder (created if missing)
- See running, failed and completed tasks, and retry failed ones

### 📁 File operations and sharing
- Create (nested folders in one go), move, copy, rename, move to trash and restore from trash
- Get direct download and streaming links, and create share links (with optional pass code and expiry)
- Preview someone else's share link and save it to your drive

<details>
<summary><b>📋 Full tool list (26 tools)</b></summary>

| Category | Tool | Description |
|---|---|---|
| Browse | `pikpak_list` | List a folder with sorting and filters |
| | `pikpak_file_info` | File details |
| | `pikpak_search` | Recursive search by keyword and type |
| | `pikpak_starred` / `pikpak_star` | Starred items / star or unstar |
| | `pikpak_recent` | Recent activity |
| | `pikpak_quota` | Storage, membership and transfer quota |
| Health | `pikpak_folder_overview` | Folder overview |
| | `pikpak_largest_files` | Largest files |
| | `pikpak_find_duplicates` | Find duplicates |
| Organize | `pikpak_organize` | Auto-sort (preview, then apply) |
| | `pikpak_batch_rename` | Batch rename (preview, then apply) |
| | `pikpak_remove_empty_folders` | Remove empty folders (preview, then apply) |
| Offline | `pikpak_offline_download` | Add tasks (several at once) |
| | `pikpak_offline_tasks` / `pikpak_retry_task` | List / retry tasks |
| Files | `pikpak_create_folder` `pikpak_move` `pikpak_copy` `pikpak_rename` | Create, move, copy, rename |
| | `pikpak_trash` / `pikpak_restore` | Move to trash / restore |
| Sharing | `pikpak_download_link` | Download and streaming links |
| | `pikpak_share` | Create a share link |
| | `pikpak_share_preview` / `pikpak_save_share` | Preview and save someone else's share |

It also comes with two prompts that supporting clients show as shortcuts: **Organize a PikPak folder** and **Free up PikPak space**. Folder names created by auto-sort are in Chinese (影片 = Video, 音樂 = Music, 圖片 = Images, 文件 = Documents, 電子書 = Ebooks, 字幕 = Subtitles, 壓縮檔 = Archives, 安裝檔 = Installers, 種子 = Torrents, 其他 = Other); use `by="extension"` or `by="month"` for language-neutral folder names.
</details>

### 🧹 Smarter duplicates (new in v1.3)
- Identical folders (e.g. `pack`, `pack(1)`, `pack(2)`) are reported as one group; their files are not listed again.
- Files count as duplicates only when hash and size match. The earliest upload is kept; for copies saved in the same batch, the one without a `(1)` / `copy` marker is kept.
- Large drives are scanned in batches: call the tool again with the same arguments to continue until `truncated` is false.

### 🔑 Personal access token (new in v1.2)
- Set `PIKPAK_TOKEN` to a token from PikPak web → Connected apps → Create personal access token. No password needed, so accounts that sign in with Google or Apple work too. It takes priority over `PIKPAK_USERNAME` / `PIKPAK_PASSWORD`.
- `pikpak_status` shows which login is active, when the token expires and which features are available.

### 🌐 WebDAV (new in v1.1)
- `pikpak_upload` / `pikpak_download`: move files or whole folders between this computer and PikPak
- `pikpak_mount`: map PikPak as a drive (Windows `net use` or rclone)
- `pikpak_stream`: stable URLs for PotPlayer / VLC / Infuse, or a local `.m3u` playlist
- WebDAV-only mode: set just `PIKPAK_WEBDAV_URL`, `PIKPAK_WEBDAV_USERNAME`, `PIKPAK_WEBDAV_PASSWORD` (from the WebDAV page in the PikPak app) and listing, creating folders, moving, copying and renaming go through WebDAV without your main password. Quota, offline download, sharing and search still need the main account.
- Passwords never appear in tool output; only a playlist you save locally contains them.

---

## 🛡️ Safety by design

Safety matters most when an AI works on your cloud drive:

- **Every bulk change is previewed first**: auto-sort, batch rename and empty-folder cleanup first return only a preview and a `plan_id`. Nothing runs until you agree. If files change after the preview, the `plan_id` no longer matches and the change is refused.
- **No permanent deletion**: files only go to the trash and can always be restored. There's no "empty trash" either.
- **No overwriting on name clashes**: if a file with the same name already exists at the destination, it's skipped and listed in the preview.
- **Your password isn't stored**: only the login token is cached (`~/.pikpak-mcp/session.json`, mode 600), which also avoids repeated logins that can trigger PikPak's anti-abuse checks.
- **Rate limiting**: scans pause briefly between folders, and batch operations handle at most 100 items per request.
- **Delete and share tools are marked destructive**, so Claude asks you before running them.

---

## 🚀 Installation (about 3 minutes)

### 1. Install uv

[uv](https://docs.astral.sh/uv/) takes care of Python and the dependencies:

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
```
```powershell
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2. Add it to the Claude desktop app

Open the config file (Claude desktop app → Settings → Developer → Edit Config):

- Windows: `%APPDATA%\Claude\claude_desktop_config.json`
- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`

Add the block below. If you already have other servers, put `"pikpak": {...}` at the same level inside `mcpServers`:

```json
{
  "mcpServers": {
    "pikpak": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Morris0120/pikpak-mcp", "pikpak-mcp"],
      "env": {
        "PIKPAK_USERNAME": "your PikPak account (email or phone)",
        "PIKPAK_PASSWORD": "your PikPak password"
      }
    }
  }
}
```

### 3. Restart Claude

**Fully quit** and reopen the Claude desktop app. When `pikpak` shows up in the tools menu, you're done. Try asking: "How much space is left on my PikPak?"

<details>
<summary><b>Claude Code</b></summary>

```bash
claude mcp add pikpak \
  -e PIKPAK_USERNAME=your_account -e PIKPAK_PASSWORD=your_password \
  -- uvx --from git+https://github.com/Morris0120/pikpak-mcp pikpak-mcp
```
</details>

<details>
<summary><b>Without uv: a local clone or pip</b></summary>

First run `git clone https://github.com/Morris0120/pikpak-mcp`, then:

```json
"pikpak": {
  "command": "uv",
  "args": ["run", "--directory", "/path/to/pikpak-mcp", "pikpak_mcp.py"],
  "env": { "PIKPAK_USERNAME": "...", "PIKPAK_PASSWORD": "..." }
}
```

Or run `pip install git+https://github.com/Morris0120/pikpak-mcp` and set `command` to `pikpak-mcp` (use the full path if it isn't found).
</details>

### Environment variables

| Variable | Required | Description |
|---|:---:|---|
| `PIKPAK_USERNAME` | ✅ | PikPak account (email, phone or username) |
| `PIKPAK_PASSWORD` | ✅ | PikPak password |
| `PIKPAK_PROXY` | | Proxy, e.g. `http://127.0.0.1:7890` or `socks5://127.0.0.1:1080` |
| `PIKPAK_SESSION_FILE` | | Token cache path, default `~/.pikpak-mcp/session.json` |
| `PIKPAK_THROTTLE` | | Pause between folder scans in seconds, default `0.15`; raise it if you get rate-limited |
| `PIKPAK_MAX_FOLDERS` | | Max folders per recursive scan, default `500` |
| `PIKPAK_LOG_LEVEL` | | `DEBUG` / `INFO` / `WARNING` (default) |

---

## 💬 Example conversation

> **You**: /Downloads is a mess, can you tidy it up?
>
> **Claude**: I took a look. /Downloads has 342 files totaling 186 GB, and 92% of that is video. The biggest subfolder is "old" (48 GB), and I found 6 groups of duplicates that would free 21 GB.
>
> Sorting by type would move things like this:
> - Video → /Downloads/影片 (214 files)
> - Subtitles → /Downloads/字幕 (63 files)
> - Archives → /Downloads/壓縮檔 (18 files)
> - …
>
> 2 files will be skipped because a file with the same name already exists at the destination. Go ahead?
>
> **You**: Yes
>
> **Claude**: Done, 340 files moved. Want me to clean the website tags out of the filenames too?

---

## ❓ FAQ

<details>
<summary><b>Getting <code>spawn uvx ENOENT</code>?</b></summary>

Claude can't find uvx. Run `where uvx` (Windows) or `which uvx` (macOS/Linux) and put the full path in `command`.
</details>

<details>
<summary><b>Login fails or asks for a captcha?</b></summary>

Check that your account and password are correct and that you can sign in on the website. If PikPak flagged too many requests in a short time, wait a while and raise `PIKPAK_THROTTLE` (e.g. `0.5`). If your connection is unstable in your region, set `PIKPAK_PROXY`.
</details>

<details>
<summary><b>Is my password safe?</b></summary>

It only lives in the Claude config file on your own computer. pikpak-mcp doesn't write it anywhere else or send it to any server other than PikPak. Don't share your config file.
</details>

<details>
<summary><b>Does it work outside Claude?</b></summary>

Yes. Any MCP client that supports stdio (Cursor, Cline, Continue, …) can use it, and the setup is much the same.
</details>

---

## ⚠️ Notes

- This project uses the community-maintained, unofficial [PikPakAPI](https://github.com/Quan666/PikPakAPI) and is **not affiliated with PikPak**. It may break for a while when PikPak changes its API.
- Follow PikPak's terms of service and your local laws, and only download and share content you have the right to use.
- Anyone who has a share link can see the shared files.

---

## 🤝 Come use it and help improve it

If you use PikPak, install it and give it a try!

- 🐛 Found a bug or have an idea? Open an [Issue](https://github.com/Morris0120/pikpak-mcp/issues)
- 🔧 Want to hack on it? Pull requests are welcome:

```bash
git clone https://github.com/Morris0120/pikpak-mcp
cd pikpak-mcp
pip install -e ".[dev]"
pytest -q   # tests run against a simulated drive, no real account needed
```

- 📣 If it helps you, share it with friends who are also drowning in PikPak files!

---

<div align="center">

## ⭐ If this project helps you, please give it a star!

Every star keeps me motivated to maintain it and add new features 🙏

[![Star History Chart](https://api.star-history.com/svg?repos=Morris0120/pikpak-mcp&type=Date)](https://star-history.com/#Morris0120/pikpak-mcp&Date)

License: [GPL-3.0](LICENSE) (because the PikPakAPI dependency is GPL-3.0)

</div>
