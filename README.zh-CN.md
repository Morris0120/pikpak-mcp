<div align="center">

# 🗂️ pikpak-mcp

**让 Claude 帮你管理、整理 PikPak 云端硬盘**

用聊天的方式浏览、搜索、脱机下载、找重复档，还能在电脑和云端之间搬文件、挂载成磁盘机。

[繁體中文](README.md) ｜ [English](README.en.md) ｜ **简体中文**

[![test](https://github.com/Morris0120/pikpak-mcp/actions/workflows/test.yml/badge.svg)](https://github.com/Morris0120/pikpak-mcp/actions/workflows/test.yml)
[![License: GPL-3.0](https://img.shields.io/badge/License-GPL--3.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![MCP](https://img.shields.io/badge/MCP-server-8A2BE2)](https://modelcontextprotocol.io)
[![GitHub stars](https://img.shields.io/github/stars/Morris0120/pikpak-mcp?style=social)](https://github.com/Morris0120/pikpak-mcp/stargazers)

</div>

---

## 💡 这是什么？

**pikpak-mcp** 是一个 [MCP（Model Context Protocol）](https://modelcontextprotocol.io) server，让 Claude 等 AI 助理可以直接操作你的 [PikPak](https://mypikpak.com) 云端硬盘。

装好之后，就不用再一个一个点开文件夹、手动改文件名、拖文件。直接跟 Claude 说「帮我把下载文件夹依类型整理好」，它会先列出打算怎么做，你同意后才会动手。

用 **PikPak 个人访问令牌**登录，不需要帐号密码，**Google／Apple 登录的帐号也能用**。

---

## 🎬 使用场景

### 📥 下载文件夹乱成一团
PikPak 脱机下载用久了，根目录或「My Pack」里塞满视频、字幕、压缩档、种子，找东西要滑很久。
> 「帮我看看 /下载 里有什么，然后依类型分文件夹整理，先给我看会怎么搬。」

### 💾 空间快满了
不知道是哪些东西在占空间，也不确定有没有重复存了好几份。
> 「我的空间快满了，帮我找出重复的文件夹、重复的文件和最大的文件，看可以省多少。」

转存别人的分享时，常常不小心存成 `合集`、`合集(1)`、`合集(2)` 好几份。pikpak-mcp 会直接告诉你「这三个文件夹内容完全一样」，保留原版、删掉副本就好。

### 🏷️ 文件名都是网站广告
下载来的文件常常叫做 `【高清影视之家发布 www.xxx.com】沙丘2.2024.1080p.mkv`，又长又难找。
> 「把 /电影 里所有文件名的网站广告都清掉。」

### 🧲 一次丢很多磁力链接
> 「把这些磁力链接都丢到 /动画/2026冬番，然后告诉我哪些失败了。」

### 📺 影集要重新编号
> 「把 /葬送的芙莉莲 的视频依序改名成 S01E01、S01E02⋯⋯」

### 💻 电脑和云端之间搬文件
> 「把桌面上的『报告』文件夹整个上传到 PikPak 的 /备份。」
> 「把 /课程/热力学 下载到我电脑的 Downloads。」

### 🎞️ 用播放器直接看
> 「把 /影集/某部剧 做成播放清单，用我的播放器打开。」

### 🔗 朋友传来分享链接
> 「这个链接里有什么？https://mypikpak.com/s/xxxx 帮我转存第二个文件。」

---

## ⏰ 什么时候需要它？

| 如果你⋯⋯ | pikpak-mcp 能帮你 |
|---|---|
| 常用 PikPak 脱机下载，文件越堆越多 | 一句话自动依类型、扩展名或月份归档 |
| 空间常常不够用 | 找出重复的文件夹、重复档、大文件、空文件夹 |
| 受不了文件名里的广告和网址 | 批量清理文件名，保留字幕组标签 |
| 常要在电脑和 PikPak 之间搬东西 | 直接上传、下载整个文件夹，或挂载成磁盘机 |
| 用 Google 登录 PikPak、没有密码 | 用个人访问令牌登录，功能一样完整 |
| 本来就在用 Claude Desktop 或 Claude Code | 加一段设置就能用，不用另外学新工具 |

---

## 🤔 跟 PikPak 官方 MCP 有什么不同？

PikPak 在「已连接应用」里也提供官方 MCP，可以列文件夹、搬移、改名、脱机下载、分享。两个可以一起装，互不冲突。pikpak-mcp 多了这些：

- **用路径操作**：直接说 `/电影/2024`，不用先查文件夹 id
- **整个云端搜索、总览、大文件排行**
- **找重复档和整个重复的文件夹**，并建议保留哪一份
- **自动归档、批量改名、清除空文件夹**，都先预览、同意才运行
- **在你自己电脑上运行的功能**：上传下载本机文件、挂载成磁盘机、产生播放清单（官方 MCP 在 PikPak 服务器上运行，碰不到你的电脑）

---

## ✨ 功能

### 🧹 整理数据（重点功能）
- **文件夹健检**：总文件数与大小、各类型占比、最大的文件、最占空间的子文件夹、最近添加的文件、空文件夹数量
- **找重复的文件夹**：内容完全相同的文件夹直接列成一组，删文件夹就好，不用看几百个文件。部分重叠的不算
- **找重复档**：哈希与大小都相同才算重复。保留最早上传的那份；同一批存进来的（几秒内），保留名称没有「(1)」「copy」「副本」标记的原版
- **自动归档**：依类型（视频、音乐、图片、文档、电子书、字幕、压缩档、安装档、种子）、扩展名或上传年月分进文件夹
- **批量改名**：清除广告网址、文本取代、正则表达式、依序编号（如 `S01E{n}{ext}`）
- **清除空文件夹**：连「只剩空文件夹的文件夹」也找得出来
- **大云端也扫得完**：文件夹少的一次扫完；很大的云端会分批扫，Claude 会自动接着扫到完成（上千个文件夹大约几分钟）

### 📂 浏览与搜索
- 列出文件夹（依名称、大小、时间排序）、文件详细信息（含视频分辨率）
- 多关键字＋类型递归搜索、星号清单、最近动态、空间与会员信息

### 🧲 脱机下载
- 一次加入多个磁力、http(s)、ed2k 链接并指定文件夹（不存在会自动创建）
- 查看下载中、失败、已完成的任务，并可重试失败的任务

### 📁 文件操作与分享
- 创建（可一次多层）、搬移、拷贝、改名、移到垃圾桶、从垃圾桶救回
- 取得直接下载链接与串流链接、创建分享链接（可加提取码和期限）
- 预览别人的分享链接、转存到自己的云端

### 💻 电脑 ⇄ 云端（需要 WebDAV）
- **上传／下载**：文件或整个文件夹，保留文件夹结构，同名的缺省跳过
- **挂载成磁盘机**：用 Windows 内置 `net use` 或 rclone 把 PikPak 变成 `P:`
- **播放器串流**：产生 PotPlayer／VLC／Infuse 可用的固定网址，或存成 `.m3u` 播放清单直接打开

<details>
<summary><b>📋 完整工具清单（31 个）</b></summary>

| 分类 | 工具 | 说明 |
|---|---|---|
| 设置 | `pikpak_status` | 检查登录方式、令牌到期日、哪些功能能用 |
| 浏览 | `pikpak_list` | 列出文件夹，可排序、筛选 |
| | `pikpak_file_info` | 文件详细信息 |
| | `pikpak_search` | 关键字＋类型递归搜索 |
| | `pikpak_starred` / `pikpak_star` | 星号清单／加或取消星号 |
| | `pikpak_recent` | 最近动态 |
| | `pikpak_quota` | 空间、会员、流量 |
| 健检 | `pikpak_folder_overview` | 文件夹总览 |
| | `pikpak_largest_files` | 大文件排行 |
| | `pikpak_find_duplicates` | 找重复的文件夹与重复档 |
| 整理 | `pikpak_organize` | 自动归档（先预览再运行） |
| | `pikpak_batch_rename` | 批量改名（先预览再运行） |
| | `pikpak_remove_empty_folders` | 清除空文件夹（先预览再运行） |
| 脱机下载 | `pikpak_offline_download` | 添加任务（可多个） |
| | `pikpak_offline_tasks` / `pikpak_retry_task` | 查看／重试任务 |
| 文件 | `pikpak_create_folder` `pikpak_move` `pikpak_copy` `pikpak_rename` | 创建、搬移、拷贝、改名 |
| | `pikpak_trash` / `pikpak_restore` | 移到垃圾桶／救回 |
| 分享 | `pikpak_download_link` | 下载与串流链接 |
| | `pikpak_share` | 创建分享 |
| | `pikpak_share_preview` / `pikpak_save_share` | 预览、转存别人的分享 |
| 电脑 ⇄ 云端 | `pikpak_upload` / `pikpak_download` | 上传下载（可整个文件夹） |
| | `pikpak_mount` | 挂载成磁盘机（net use / rclone） |
| | `pikpak_stream` | 播放器串流网址、`.m3u` 播放清单 |

另外附两个 prompt（支持的用户端可以当快捷指令）：**整理 PikPak 文件夹**、**清理 PikPak 空间**。
</details>

---

## 🛡️ 安全设计

把云端硬盘交给 AI 操作，安全最重要：

- **大量变更一律先预览**：归档、批量改名、清空文件夹第一次只会回传预览和一组 `plan_id`，你同意后才会运行。预览之后如果文件有变动，`plan_id` 会对不上，就拒绝运行。
- **找重复只找不删**：要删的话，Claude 会先列出清单问你。
- **不提供永久删除**：只会移到垃圾桶，都可以救回。也没有清空垃圾桶的功能。
- **不会撞名覆盖**：目的地已有同名文件就跳过，并在预览中列出。
- **可以完全不用密码**：推荐用个人访问令牌登录，随时可以在 PikPak 网页撤销。用帐号密码时也只缓存登录 token（`~/.pikpak-mcp/session.json`，权限 600），不存密码。
- **令牌和密码不会出现在对话里**：`pikpak_status` 只显示登录方式和令牌到期日；挂载与串流工具回传的指令和网址都把密码遮掉，只有你指定存到本机的 `.m3u` 播放清单会含 WebDAV 密码。
- **限流保护**：扫描之间会自动间隔，批量操作每次最多 100 个。
- **删除和分享类工具会标记为 destructive**，Claude 会先问过你才运行。

---

## 🚀 安装与设置（约 5 分钟）

### 1. 安装 uv

[uv](https://docs.astral.sh/uv/) 会自动处理 Python 和相依套件：

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
```
```powershell
# Windows（PowerShell）
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2. 准备登录数据

1. **个人访问令牌（推荐）**：PikPak 网页 →「已连接应用」→「创建个人访问令牌」，拷贝产生的令牌。
2. **WebDAV（选用）**：在 PikPak 的「已连接应用」打开 WebDAV，记下页面上的服务器网址（例如 `dav.pikpak.ai`，不用加 `https://`）、帐号、密码。上传下载本机文件、挂载磁盘机、播放清单需要它。

### 3. 加到 Claude 桌面 App

打开设置档（Claude 桌面 App →「设置」→「开发者」→「编辑设置」）：

- Windows：`%APPDATA%\Claude\claude_desktop_config.json`
- macOS：`~/Library/Application Support/Claude/claude_desktop_config.json`

加入以下内容。如果已经有其他 server，把 `"pikpak": {...}` 加在 `mcpServers` 里的同一层就好：

```json
{
  "mcpServers": {
    "pikpak": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Morris0120/pikpak-mcp", "pikpak-mcp"],
      "env": {
        "PIKPAK_TOKEN": "粘贴个人访问令牌",
        "PIKPAK_WEBDAV_URL": "dav.pikpak.ai",
        "PIKPAK_WEBDAV_USERNAME": "WebDAV 帐号",
        "PIKPAK_WEBDAV_PASSWORD": "WebDAV 密码"
      }
    }
  }
}
```

没用到的字段可以删掉或留空 `""`，**不要留着说明文本**，不然程序会拿它去登录。

| 你填了 | 能用的功能 |
|---|---|
| 令牌 + WebDAV | 全部 |
| 只有令牌 | 全部，除了上传、挂载、播放清单（下载到电脑只能单一文件） |
| 只有 WebDAV | 浏览、搬移、拷贝、改名、建文件夹、上传下载、挂载、播放清单 |

不想用令牌也可以改填 `PIKPAK_USERNAME` / `PIKPAK_PASSWORD`（只适用有设置密码的帐号）。两者都填时优先用令牌。

### 4. 完全关闭再重开 Claude

只按窗口的 ✕ 不会真的关掉。Windows 请到右下角系统匣（时钟旁的 `^`）对 Claude 图标按右键选「结束」；macOS 用菜单「Quit Claude」。重新打开后，对 Claude 说：

> 「检查 PikPak 连接」

它会用 `pikpak_status` 告诉你目前的版本、哪些功能能用、令牌哪天到期、哪里要修。uvx 每次启动都会抓 GitHub 上的最新版，之后更新也只要重开 Claude。

<details>
<summary><b>使用 Claude Code</b></summary>

```bash
claude mcp add pikpak \
  -e PIKPAK_TOKEN=你的个人访问令牌 \
  -e PIKPAK_WEBDAV_URL=dav.pikpak.ai -e PIKPAK_WEBDAV_USERNAME=WebDAV帐号 -e PIKPAK_WEBDAV_PASSWORD=WebDAV密码 \
  -- uvx --from git+https://github.com/Morris0120/pikpak-mcp pikpak-mcp
```
</details>

<details>
<summary><b>不用 uvx、改用本机文件夹或 pip</b></summary>

先 `git clone https://github.com/Morris0120/pikpak-mcp`，然后：

```json
"pikpak": {
  "command": "uv",
  "args": ["run", "--directory", "C:\\path\\to\\pikpak-mcp", "pikpak_mcp.py"],
  "env": { "PIKPAK_TOKEN": "..." }
}
```

或是 `pip install git+https://github.com/Morris0120/pikpak-mcp`，再把 `command` 设成 `pikpak-mcp`（找不到的话填完整路径）。
</details>

### 环境变量

| 变量 | 必填 | 说明 |
|---|:---:|---|
| `PIKPAK_TOKEN` | ✅* | 个人访问令牌（推荐） |
| `PIKPAK_USERNAME` | ✅* | PikPak 帐号（email、手机或用户名），没有令牌时使用 |
| `PIKPAK_PASSWORD` | ✅* | PikPak 密码 |
| `PIKPAK_WEBDAV_URL` | ✅* | WebDAV 服务器网址，没加 `https://` 会自动补上 |
| `PIKPAK_WEBDAV_USERNAME` | | WebDAV 帐号（没填就用 `PIKPAK_USERNAME`） |
| `PIKPAK_WEBDAV_PASSWORD` | | WebDAV 密码 |
| `PIKPAK_PROXY` | | 代理，如 `http://127.0.0.1:7890`、`socks5://127.0.0.1:1080` |
| `PIKPAK_SESSION_FILE` | | 帐号密码登录时的 token 缓存位置，缺省 `~/.pikpak-mcp/session.json` |
| `PIKPAK_THROTTLE` | | 扫描间隔秒数，缺省 `0.15`，被限流时可调高 |
| `PIKPAK_MAX_FOLDERS` | | 每次调用最多扫几个文件夹，缺省 `1500`，没扫完会分批接着扫 |
| `PIKPAK_SCAN_SECONDS` | | 每次调用最多扫几秒，缺省 `40` |
| `PIKPAK_MAX_TOTAL_FOLDERS` | | 一次完整扫描的总文件夹上限，缺省 `50000` |
| `PIKPAK_LOG_LEVEL` | | `DEBUG` / `INFO` / `WARNING`（缺省） |

\* 令牌、帐号密码、WebDAV（网址＋帐密）至少要设置一种。

---

## 💬 对话范例

> **你**：我的空间快满了，帮我看看
>
> **Claude**：整个云端有 12,400 个文件、3.2 TB。找到 3 组内容完全相同的文件夹，例如 `合集`、`合集(1)`、`合集(2)`，删掉副本可以省 96 GB；另外还有 410 组重复档，可以再省 52 GB。
>
> 要删的副本如下（保留没有编号的原版）：
> - `合集(1)`、`合集(2)` — 各 35.2 GB
> - `另一个合集(1)` — 25.6 GB
> - ⋯⋯
>
> 要把这些移到垃圾桶吗？之后还能救回。
>
> **你**：好
>
> **Claude**：已经移到垃圾桶。要不要接着看那 410 组重复档？

---

## 🗃️ 归档规则

| 类型 | 实际创建的文件夹名 | 扩展名 |
|---|---|---|
| 视频 | `影片` | mp4 mkv avi mov wmv flv webm m4v ts m2ts rmvb rm mpg mpeg 3gp vob |
| 音乐 | `音樂` | mp3 flac wav aac m4a ogg wma ape opus alac dsf dff |
| 图片 | `圖片` | jpg jpeg png gif webp bmp heic heif tif tiff svg raw cr2 cr3 nef arw dng psd |
| 文件 | `文件` | pdf doc docx xls xlsx ppt pptx txt md csv odt ods odp rtf pages numbers key |
| 电子书 | `電子書` | epub mobi azw azw3 djvu fb2 cbz cbr |
| 字幕 | `字幕` | srt ass ssa vtt sub idx sup |
| 压缩文件 | `壓縮檔` | zip rar 7z tar gz tgz bz2 xz zst iso img |
| 安装文件 | `安裝檔` | exe msi dmg pkg apk ipa deb rpm appimage xapk |
| 种子 | `種子` | torrent |
| 其他 | `其他` | 以上都不是 |

文件名清理（`clean` 模式）会移除含网址或推广字样的括号标签（如 `【www.xxx.com】`、`[电影天堂…]`）、开头结尾的网址和 `@帐号`，并整理多余的空白与点。字幕组标签（如 `[SubsPlease]`）和 `(1080p)` 这类信息则会保留。

---

## ❓ 常见问题

<details>
<summary><b>我是用 Google（或 Apple）登录 PikPak，没有密码怎么办？</b></summary>

用个人访问令牌就好：PikPak 网页 →「已连接应用」→「创建个人访问令牌」，填进 `PIKPAK_TOKEN`。所有功能都能用。
</details>

<details>
<summary><b>出现 <code>spawn uvx ENOENT</code>？</b></summary>

代表 Claude 找不到 uvx。在终端机运行 `where uvx`（Windows）或 `which uvx`（macOS／Linux），把查到的完整路径填进 `command`（Windows 路径的反斜线要写两次，例如 `"C:\\Users\\你\\.local\\bin\\uvx.exe"`）。
</details>

<details>
<summary><b>令牌过期或被拒绝？</b></summary>

对 Claude 说「检查 PikPak 连接」，`pikpak_status` 会显示令牌到期日和错误原因。过期或撤销的话，到 PikPak 网页重新创建一个，更新 `PIKPAK_TOKEN` 后重开 Claude。
</details>

<details>
<summary><b>WebDAV 连不上？</b></summary>

先用「检查 PikPak 连接」看错误消息。`401` 代表 WebDAV 帐密错误，要填的是 PikPak WebDAV 页面上的那组，不是主帐号密码。Windows 内置的 `net use` 挂载单档上限约 50 MB，大文件请改用 rclone。
</details>

<details>
<summary><b>用帐号密码登录时失败或要求验证码？</b></summary>

确认帐号密码能在网页版登录。如果是短时间内操作太频繁被 PikPak 风控，请等一阵子，并把 `PIKPAK_THROTTLE` 调高（例如 `0.5`）。最简单的做法是改用个人访问令牌。
</details>

<details>
<summary><b>扫描很久，或结果显示 <code>truncated: true</code>？</b></summary>

云端很大时会分批扫描，每批最多 40 秒，Claude 会自动接着扫，直到 `truncated` 变成 `false`。上千个文件夹大约要几分钟。
</details>

<details>
<summary><b>移到垃圾桶后，空间没有马上变多？</b></summary>

PikPak 的空间统计可能会延迟更新。垃圾桶里的文件也可能仍算在用量里，要等 PikPak 自动清除，或你自己在 PikPak 里清空垃圾桶。pikpak-mcp 刻意不提供清空垃圾桶。
</details>

<details>
<summary><b>我的令牌和密码安全吗？</b></summary>

它们只存在你自己电脑的 Claude 设置档里，pikpak-mcp 不会把它们写到别的地方，也不会传给 PikPak 以外的服务器，工具回传给 Claude 的内容也不会包含它们。请不要把设置档分享给别人。令牌可以随时在 PikPak 网页撤销。
</details>

<details>
<summary><b>可以用在 Claude 以外的工具吗？</b></summary>

可以。任何支持 MCP stdio 的用户端（Cursor、Cline、Continue 等）都能用，设置方式大同小异。
</details>

---

## ⚠️ 注意事项

- 本项目使用社群维护的非官方 [PikPakAPI](https://github.com/Quan666/PikPakAPI)，**与 PikPak 官方无关**。PikPak 改版时可能暂时失效。
- 依 PikPak 网页上的说明，通过 WebDAV、MCP、个人访问令牌连接的应用，共用你每月传输额度的 25%。大量下载或串流时请留意额度。
- 请遵守 PikPak 服务条款与当地法律，只下载、分享你有权使用的内容。
- 分享链接一旦创建，拿到链接的人就能看到文件。

---

## 🤝 欢迎一起使用、一起改进

如果你也是 PikPak 用户，欢迎直接装起来试试看！

- 🐛 遇到问题或有功能建议，欢迎开 [Issue](https://github.com/Morris0120/pikpak-mcp/issues)
- 🔧 想自己改，欢迎发 Pull Request：

```bash
git clone https://github.com/Morris0120/pikpak-mcp
cd pikpak-mcp
pip install -e ".[dev]"
pytest -q   # 测试用仿真的云端硬盘和 WebDAV，不需要真的帐号
```

- 📣 觉得好用的话，分享给同样被 PikPak 文件淹没的朋友吧！

---

<div align="center">

## ⭐ 如果这个项目对你有帮助，请帮忙按颗星星！

你的星星是我持续维护和加新功能最大的动力 🙏

[![Star History Chart](https://api.star-history.com/svg?repos=Morris0120/pikpak-mcp&type=Date)](https://star-history.com/#Morris0120/pikpak-mcp&Date)

授权：[GPL-3.0](LICENSE)（因相依的 PikPakAPI 采用 GPL-3.0）

</div>
