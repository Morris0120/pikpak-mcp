<div align="center">

# 🗂️ pikpak-mcp

**Let Claude manage and tidy up your PikPak cloud drive**

Browse, search, offline-download and find duplicates by chatting, move files between your computer and the cloud, or mount PikPak as a drive.

[繁體中文](README.md) ｜ **English** ｜ [简体中文](README.zh-CN.md)

[![test](https://github.com/Morris0120/pikpak-mcp/actions/workflows/test.yml/badge.svg)](https://github.com/Morris0120/pikpak-mcp/actions/workflows/test.yml)
[![License: GPL-3.0](https://img.shields.io/badge/License-GPL--3.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![MCP](https://img.shields.io/badge/MCP-server-8A2BE2)](https://modelcontextprotocol.io)
[![GitHub stars](https://img.shields.io/github/stars/Morris0120/pikpak-mcp?style=social)](https://github.com/Morris0120/pikpak-mcp/stargazers)

</div>

---

## 💡 What is this?

**pikpak-mcp** is an [MCP (Model Context Protocol)](https://modelcontextprotocol.io) server that lets Claude and other AI assistants work directly with your [PikPak](https://mypikpak.com) cloud drive.

Once it is set up, you no longer open folders one by one, rename files by hand or drag things around. Tell Claude "sort my Downloads folder by type" and it shows you the plan first, then acts only after you agree.

It signs in with a **PikPak personal access token**, so no password is needed and **accounts that sign in with Google or Apple work too**.

---

## 🎬 Use cases

### 📥 A messy downloads folder
After a while of offline downloading, the root folder or "My Pack" fills up with videos, subtitles, archives and torrents.
> "Show me what's in /Downloads and sort it into folders by type. Show me the moves first."

### 💾 Running out of space
You don't know what is taking up space, or whether you saved the same thing several times.
> "I'm almost out of space. Find duplicate folders, duplicate files and the biggest files, and tell me how much I can free."

Saving other people's shares often leaves you with `pack`, `pack(1)` and `pack(2)`. pikpak-mcp tells you directly that the three folders are identical, so you keep the original and delete the copies.

### 🏷️ File names full of website ads
Downloads are often named like `[www.example.com] Dune.Part.Two.2024.1080p.mkv`.
> "Remove the website ads from every file name in /Movies."

### 🧲 Lots of magnet links at once
> "Add all of these magnet links to /Anime/Winter-2026 and tell me which ones failed."

### 📺 Renumbering a series
> "Rename the videos in /Frieren to S01E01, S01E02 and so on."

### 💻 Moving files between your computer and the cloud
> "Upload the 'Reports' folder on my desktop to /Backup on PikPak."
> "Download /Courses/Thermodynamics to my Downloads folder."

### 🎞️ Watching in your own player
> "Make a playlist of /Shows/Some Series and open it in my player."

### 🔗 A friend sent a share link
> "What's in https://mypikpak.com/s/xxxx? Save the second file to my drive."

---

## ⏰ When do you need it?

| If you… | pikpak-mcp helps you |
|---|---|
| Use PikPak offline downloads a lot and files keep piling up | Sort by type, extension or month in one sentence |
| Often run short of space | Find duplicate folders, duplicate files, large files and empty folders |
| Hate ads and URLs in file names | Clean names in bulk while keeping release-group tags |
| Move things between your computer and PikPak often | Upload and download whole folders, or mount PikPak as a drive |
| Sign in to PikPak with Google and have no password | Sign in with a personal access token, with every feature available |
| Already use Claude Desktop or Claude Code | Add one config block, nothing new to learn |

---

## 🤔 How is it different from PikPak's official MCP?

PikPak also offers an official MCP under "Connected apps". It can list folders, move, rename, offline-download and share. You can install both; they don't conflict. pikpak-mcp adds:

- **Paths instead of ids**: say `/Movies/2024` without looking up folder ids
- **Drive-wide search, overview and largest-file ranking**
- **Duplicate files and whole duplicate folders**, with a suggestion of which copy to keep
- **Auto-sorting, bulk renaming and empty-folder cleanup**, each previewed and applied only after you agree
- **Features that run on your own computer**: uploading and downloading local files, mounting a drive, making playlists (the official MCP runs on PikPak's servers and can't reach your computer)

---

## ✨ Features

### 🧹 Organizing (the main feature)
- **Folder health check**: file count and total size, share by type, largest files, biggest subfolders, recent additions, number of empty folders
- **Duplicate folders**: folders with identical contents are reported as one group, so you delete a folder instead of reviewing hundreds of files. Partial overlaps don't count
- **Duplicate files**: files count as duplicates only when hash and size both match. The earliest upload is kept; for copies saved in the same batch (within seconds), the one without a "(1)", "copy" or "副本" marker is kept
- **Auto-sort**: by type (video, music, images, documents, e-books, subtitles, archives, installers, torrents), extension or upload month
- **Bulk rename**: remove ad URLs, find and replace, regular expressions, sequential numbering (e.g. `S01E{n}{ext}`)
- **Empty-folder cleanup**: also finds folders that contain only empty folders
- **Large drives get scanned completely**: small drives are scanned in one pass; large ones in batches, and Claude keeps going until the scan finishes (a few minutes for a thousand folders)

### 📂 Browsing and search
- List folders (sort by name, size or date), file details (including video resolution)
- Multi-keyword and type search through subfolders, starred items, recent activity, storage and membership info

### 🧲 Offline downloads
- Add several magnet, http(s) or ed2k links at once into a chosen folder (created if missing)
- See running, failed and finished tasks, and retry failed ones

### 📁 File operations and sharing
- Create (several levels at once), move, copy, rename, move to trash, restore from trash
- Direct download and streaming links, share links (with optional pass code and expiry)
- Preview someone else's share link and save it to your drive

### 💻 Computer ⇄ cloud (needs WebDAV)
- **Upload / download**: files or whole folders, keeping the folder structure; existing names are skipped by default
- **Mount as a drive**: turn PikPak into `P:` with Windows' built-in `net use` or rclone
- **Player streaming**: stable URLs for PotPlayer / VLC / Infuse, or a `.m3u` playlist opened directly

<details>
<summary><b>📋 Full tool list (31 tools)</b></summary>

| Group | Tool | Description |
|---|---|---|
| Setup | `pikpak_status` | Shows the active login, token expiry and available features |
| Browse | `pikpak_list` | List a folder, with sorting and filtering |
| | `pikpak_file_info` | File details |
| | `pikpak_search` | Keyword and type search through subfolders |
| | `pikpak_starred` / `pikpak_star` | Starred items / star or unstar |
| | `pikpak_recent` | Recent activity |
| | `pikpak_quota` | Storage, membership, transfer quota |
| Health | `pikpak_folder_overview` | Folder overview |
| | `pikpak_largest_files` | Largest files |
| | `pikpak_find_duplicates` | Duplicate folders and duplicate files |
| Organize | `pikpak_organize` | Auto-sort (preview, then apply) |
| | `pikpak_batch_rename` | Bulk rename (preview, then apply) |
| | `pikpak_remove_empty_folders` | Remove empty folders (preview, then apply) |
| Offline | `pikpak_offline_download` | Add tasks (several at once) |
| | `pikpak_offline_tasks` / `pikpak_retry_task` | View / retry tasks |
| Files | `pikpak_create_folder` `pikpak_move` `pikpak_copy` `pikpak_rename` | Create, move, copy, rename |
| | `pikpak_trash` / `pikpak_restore` | Move to trash / restore |
| Share | `pikpak_download_link` | Download and streaming links |
| | `pikpak_share` | Create a share |
| | `pikpak_share_preview` / `pikpak_save_share` | Preview and save someone else's share |
| Computer ⇄ cloud | `pikpak_upload` / `pikpak_download` | Upload and download (whole folders too) |
| | `pikpak_mount` | Mount as a drive (net use / rclone) |
| | `pikpak_stream` | Player URLs, `.m3u` playlists |

Two prompts are included as well (clients that support them show them as shortcuts): **Organize a PikPak folder** and **Free up PikPak space**.
</details>

---

## 🛡️ Safety by design

When an AI handles your cloud drive, safety comes first:

- **Bulk changes are always previewed**: sorting, bulk renaming and empty-folder cleanup first return only a preview and a `plan_id`, and run only after you agree. If files change after the preview, the `plan_id` no longer matches and the change is refused.
- **Duplicate search only finds**: before anything is deleted, Claude lists it and asks you.
- **No permanent deletion**: items only go to the trash and can be restored. There is no "empty trash" either.
- **No overwriting on name clashes**: if the destination already has the same name, the item is skipped and listed in the preview.
- **You can skip passwords entirely**: sign in with a personal access token, which you can revoke on the PikPak website at any time. With username and password, only the login token is cached (`~/.pikpak-mcp/session.json`, mode 600), never the password.
- **Tokens and passwords never appear in the chat**: `pikpak_status` shows only the login type and token expiry; mount and stream tools mask passwords in commands and URLs. Only a `.m3u` playlist you choose to save locally contains the WebDAV password.
- **Rate limiting**: scans pause between requests, and bulk operations handle at most 100 items at a time.
- **Delete and share tools are marked destructive**, so Claude asks before running them.

---

## 🚀 Installation (about 5 minutes)

### 1. Install uv

[uv](https://docs.astral.sh/uv/) takes care of Python and dependencies:

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
```
```powershell
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2. Get your sign-in details

1. **Personal access token (recommended)**: PikPak website → "Connected apps" → "Create personal access token", then copy the token.
2. **WebDAV (optional)**: turn on WebDAV under "Connected apps" in PikPak and note the server address shown there (for example `dav.pikpak.ai`; `https://` is optional), username and password. Uploading and downloading local files, mounting a drive and playlists need it.

### 3. Add it to Claude Desktop

Open the config file (Claude Desktop → Settings → Developer → Edit Config):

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
        "PIKPAK_TOKEN": "paste your personal access token",
        "PIKPAK_WEBDAV_URL": "dav.pikpak.ai",
        "PIKPAK_WEBDAV_USERNAME": "WebDAV username",
        "PIKPAK_WEBDAV_PASSWORD": "WebDAV password"
      }
    }
  }
}
```

Delete fields you don't use or leave them empty (`""`). **Don't leave the placeholder text in**, or it will be used to sign in.

| You filled in | Available features |
|---|---|
| Token + WebDAV | Everything |
| Token only | Everything except upload, mount and playlists (downloads to your computer are single files only) |
| WebDAV only | Browse, move, copy, rename, create folders, upload and download, mount, playlists |

Instead of a token you can set `PIKPAK_USERNAME` / `PIKPAK_PASSWORD` (only for accounts that have a password). If both are set, the token wins.

### 4. Quit Claude completely and reopen it

Closing the window with ✕ doesn't quit it. On Windows, right-click the Claude icon in the system tray (the `^` next to the clock) and choose Quit; on macOS use "Quit Claude". After reopening, tell Claude:

> "Check my PikPak connection"

It uses `pikpak_status` to show the current version, which features work, when your token expires and what needs fixing. uvx fetches the latest version from GitHub on every start, so updating is just a restart.

<details>
<summary><b>Using Claude Code</b></summary>

```bash
claude mcp add pikpak \
  -e PIKPAK_TOKEN=your-personal-access-token \
  -e PIKPAK_WEBDAV_URL=dav.pikpak.ai -e PIKPAK_WEBDAV_USERNAME=webdav-user -e PIKPAK_WEBDAV_PASSWORD=webdav-password \
  -- uvx --from git+https://github.com/Morris0120/pikpak-mcp pikpak-mcp
```
</details>

<details>
<summary><b>Without uvx: a local folder or pip</b></summary>

First `git clone https://github.com/Morris0120/pikpak-mcp`, then:

```json
"pikpak": {
  "command": "uv",
  "args": ["run", "--directory", "C:\\path\\to\\pikpak-mcp", "pikpak_mcp.py"],
  "env": { "PIKPAK_TOKEN": "..." }
}
```

Or `pip install git+https://github.com/Morris0120/pikpak-mcp` and set `command` to `pikpak-mcp` (use the full path if it isn't found).
</details>

### Environment variables

| Variable | Required | Description |
|---|:---:|---|
| `PIKPAK_TOKEN` | ✅* | Personal access token (recommended) |
| `PIKPAK_USERNAME` | ✅* | PikPak account (email, phone or username), used when there is no token |
| `PIKPAK_PASSWORD` | ✅* | PikPak password |
| `PIKPAK_WEBDAV_URL` | ✅* | WebDAV server address; `https://` is added if missing |
| `PIKPAK_WEBDAV_USERNAME` | | WebDAV username (falls back to `PIKPAK_USERNAME`) |
| `PIKPAK_WEBDAV_PASSWORD` | | WebDAV password |
| `PIKPAK_PROXY` | | Proxy, e.g. `http://127.0.0.1:7890`, `socks5://127.0.0.1:1080` |
| `PIKPAK_SESSION_FILE` | | Token cache for username/password login, default `~/.pikpak-mcp/session.json` |
| `PIKPAK_THROTTLE` | | Seconds between scan requests, default `0.15`; raise it if you get rate-limited |
| `PIKPAK_MAX_FOLDERS` | | Folders scanned per call, default `1500`; unfinished scans continue in batches |
| `PIKPAK_SCAN_SECONDS` | | Seconds of scanning per call, default `40` |
| `PIKPAK_MAX_TOTAL_FOLDERS` | | Folder limit for one complete scan, default `50000` |
| `PIKPAK_LOG_LEVEL` | | `DEBUG` / `INFO` / `WARNING` (default) |

\* Set at least one of: token, username and password, or WebDAV (address plus credentials).

---

## 💬 Example conversation

> **You**: I'm almost out of space, take a look
>
> **Claude**: Your drive has 12,400 files, 3.2 TB in total. I found 3 groups of identical folders, such as `pack`, `pack(1)` and `pack(2)`; deleting the copies frees 96 GB. There are also 410 groups of duplicate files worth another 52 GB.
>
> These copies would go (the originals without a number stay):
> - `pack(1)`, `pack(2)` — 35.2 GB each
> - `another-pack(1)` — 25.6 GB
> - …
>
> Move them to the trash? You can still restore them later.
>
> **You**: Yes
>
> **Claude**: Done, they're in the trash. Want to go through the 410 duplicate file groups next?

---

## 🗃️ Sorting rules

The folder names below are the actual names pikpak-mcp creates (in Chinese).

| Folder | Extensions |
|---|---|
| 影片 (video) | mp4 mkv avi mov wmv flv webm m4v ts m2ts rmvb rm mpg mpeg 3gp vob |
| 音樂 (music) | mp3 flac wav aac m4a ogg wma ape opus alac dsf dff |
| 圖片 (images) | jpg jpeg png gif webp bmp heic heif tif tiff svg raw cr2 cr3 nef arw dng psd |
| 文件 (documents) | pdf doc docx xls xlsx ppt pptx txt md csv odt ods odp rtf pages numbers key |
| 電子書 (e-books) | epub mobi azw azw3 djvu fb2 cbz cbr |
| 字幕 (subtitles) | srt ass ssa vtt sub idx sup |
| 壓縮檔 (archives) | zip rar 7z tar gz tgz bz2 xz zst iso img |
| 安裝檔 (installers) | exe msi dmg pkg apk ipa deb rpm appimage xapk |
| 種子 (torrents) | torrent |
| 其他 (other) | anything else |

Name cleaning (`clean` mode) removes bracketed tags that contain URLs or promotional words (such as `【www.xxx.com】`), URLs and `@handles` at the start or end, and extra spaces and dots. Release-group tags such as `[SubsPlease]` and details such as `(1080p)` are kept.

---

## ❓ FAQ

<details>
<summary><b>I sign in to PikPak with Google (or Apple) and have no password.</b></summary>

Use a personal access token: PikPak website → "Connected apps" → "Create personal access token", and put it in `PIKPAK_TOKEN`. Every feature works.
</details>

<details>
<summary><b>I get <code>spawn uvx ENOENT</code>.</b></summary>

Claude can't find uvx. Run `where uvx` (Windows) or `which uvx` (macOS / Linux) in a terminal and put the full path in `command` (on Windows, double every backslash, e.g. `"C:\\Users\\you\\.local\\bin\\uvx.exe"`).
</details>

<details>
<summary><b>My token expired or was rejected.</b></summary>

Tell Claude "Check my PikPak connection"; `pikpak_status` shows the token's expiry and the error. If it expired or was revoked, create a new one on the PikPak website, update `PIKPAK_TOKEN` and restart Claude.
</details>

<details>
<summary><b>WebDAV won't connect.</b></summary>

Check the error with "Check my PikPak connection" first. `401` means the WebDAV credentials are wrong: use the ones shown on PikPak's WebDAV page, not your main account. A drive mounted with Windows' built-in `net use` has a file size limit of about 50 MB; use rclone for large files.
</details>

<details>
<summary><b>Username/password login fails or asks for a captcha.</b></summary>

Make sure the credentials work on the website. If PikPak flagged too many requests in a short time, wait a while and raise `PIKPAK_THROTTLE` (e.g. `0.5`). The simplest fix is to switch to a personal access token.
</details>

<details>
<summary><b>The scan takes a long time, or the result says <code>truncated: true</code>.</b></summary>

Large drives are scanned in batches of up to 40 seconds each, and Claude keeps going until `truncated` becomes `false`. A thousand folders take a few minutes.
</details>

<details>
<summary><b>I moved things to the trash but my free space didn't grow right away.</b></summary>

PikPak's storage numbers can take a while to update. Items in the trash may also still count toward your usage until PikPak removes them or you empty the trash yourself in PikPak. pikpak-mcp deliberately can't empty the trash.
</details>

<details>
<summary><b>Are my token and password safe?</b></summary>

They live only in the Claude config file on your own computer. pikpak-mcp doesn't write them anywhere else or send them to any server other than PikPak, and tool results sent to Claude never contain them. Don't share your config file. You can revoke the token on the PikPak website at any time.
</details>

<details>
<summary><b>Does it work outside Claude?</b></summary>

Yes. Any client that supports MCP over stdio (Cursor, Cline, Continue and others) works, with a similar config.
</details>

---

## ⚠️ Notes

- This project uses the community-maintained, unofficial [PikPakAPI](https://github.com/Quan666/PikPakAPI) and **is not affiliated with PikPak**. It may stop working for a while when PikPak changes things.
- According to PikPak's website, apps connected through WebDAV, MCP or personal access tokens share 25% of your monthly transfer quota. Keep an eye on it when downloading or streaming a lot.
- Follow PikPak's terms of service and your local laws, and only download or share content you have the right to use.
- Anyone with a share link can see the shared files.

---

## 🤝 Come use it and help improve it

If you use PikPak too, give it a try!

- 🐛 Found a problem or have an idea? Open an [Issue](https://github.com/Morris0120/pikpak-mcp/issues)
- 🔧 Want to change something? Pull requests are welcome:

```bash
git clone https://github.com/Morris0120/pikpak-mcp
cd pikpak-mcp
pip install -e ".[dev]"
pytest -q   # tests use a simulated drive and WebDAV server, no real account needed
```

- 📣 If it helps you, share it with friends who are drowning in PikPak files too!

---

<div align="center">

## ⭐ If this project helps you, please give it a star!

Stars are the biggest motivation to keep maintaining it and adding features 🙏

[![Star History Chart](https://api.star-history.com/svg?repos=Morris0120/pikpak-mcp&type=Date)](https://star-history.com/#Morris0120/pikpak-mcp&Date)

License: [GPL-3.0](LICENSE) (because the PikPakAPI dependency is GPL-3.0)

</div>
