<div align="center">

# 🗂️ pikpak-mcp

**让 Claude 帮你管理、整理 PikPak 云盘**

用聊天的方式浏览、搜索、离线下载，一句话就能把乱成一团的文件夹整理干净。

[繁體中文](README.md) ｜ [English](README.en.md) ｜ **简体中文**

[![test](https://github.com/Morris0120/pikpak-mcp/actions/workflows/test.yml/badge.svg)](https://github.com/Morris0120/pikpak-mcp/actions/workflows/test.yml)
[![License: GPL-3.0](https://img.shields.io/badge/License-GPL--3.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![MCP](https://img.shields.io/badge/MCP-server-8A2BE2)](https://modelcontextprotocol.io)
[![GitHub stars](https://img.shields.io/github/stars/Morris0120/pikpak-mcp?style=social)](https://github.com/Morris0120/pikpak-mcp/stargazers)

</div>

---

## 💡 这是什么？

**pikpak-mcp** 是一个 [MCP（Model Context Protocol）](https://modelcontextprotocol.io) server，让 Claude 等 AI 助手可以直接操作你的 [PikPak](https://mypikpak.com) 云盘。

装好之后，就不用再一个一个点开文件夹、手动改文件名、拖文件。直接跟 Claude 说「帮我把下载文件夹按类型整理好」，它会先列出打算怎么做，你同意后才会动手。

---

## 🎬 使用场景

以下这些情况，你应该会用得到：

### 📥 下载文件夹乱成一团
PikPak 离线下载用久了，根目录或「My Pack」里塞满视频、字幕、压缩包、种子，找东西要翻很久。
> 「帮我看看 /下载 里有什么，然后按类型分文件夹整理，先给我看会怎么搬。」

### 🏷️ 文件名都是网站广告
下载来的文件常常叫做 `【高清影视之家发布 www.xxx.com】沙丘2.2024.1080p.mkv`，又长又难找。
> 「把 /电影 里所有文件名的网站广告都清掉。」

### 💾 空间快满了
不知道是哪些东西在占空间，也不确定有没有重复下载。
> 「我的空间快满了，帮我找出重复的文件和最大的文件，看可以省多少。」

### 🧲 一次丢很多磁力链接
追番、追剧、下载课程时，一次有十几个链接要加。
> 「把这些磁力链接都丢到 /动画/2026冬番，然后告诉我哪些失败了。」

### 📺 剧集要重新编号
一季的文件名格式不一致，播放器排序乱掉。
> 「把 /葬送的芙莉莲 的视频按顺序重命名为 S01E01、S01E02⋯⋯」

### 🔗 朋友传来分享链接
想先看看里面有什么，再挑几个转存。
> 「这个链接里有什么？https://mypikpak.com/s/xxxx 帮我转存第二个文件。」

### 🔍 忘记文件放哪
> 「帮我找热力学的讲义 PDF。」

---

## ⏰ 什么时候需要它？

| 如果你⋯⋯ | pikpak-mcp 能帮你 |
|---|---|
| 常用 PikPak 离线下载，文件越堆越多 | 一句话自动按类型、扩展名或月份归档 |
| 受不了文件名里的广告和网址 | 批量清理文件名，保留字幕组标签 |
| 空间常常不够用 | 找出重复文件、大文件、空文件夹 |
| 手机或电脑不方便一直开 PikPak | 在 Claude 里用聊天的方式完成所有操作 |
| 想把云盘整理工作自动化 | 搭配 Claude 的定时任务定期整理 |
| 本来就在用 Claude Desktop 或 Claude Code | 加一段配置就能用，不用另外学新工具 |

如果你只是偶尔上传一两个文件，可能不太需要它。但只要你的 PikPak 开始让你觉得「好乱、找不到、空间不够」，就是用它的时候了。

---

## ✨ 功能

### 🧹 整理数据（重点功能）
- **文件夹体检**：总文件数与大小、各类型占比、最大的文件、最占空间的子文件夹、最近添加的文件、空文件夹数量
- **自动归档**：按类型（视频、音乐、图片、文档、电子书、字幕、压缩包、安装包、种子）、扩展名或上传年月分进文件夹
- **批量改名**：清除广告网址、文本取代、正则表达式、按顺序编号（如 `S01E{n}{ext}`）
- **找重复文件**：用文件哈希比对最准确，并标出建议保留哪一份、可省多少空间
- **清除空文件夹**：连「只剩空文件夹的文件夹」也找得出来

### 📂 浏览与搜索
- 列出文件夹（按名称、大小、时间排序）、文件详细信息（含视频分辨率）
- 多关键字＋类型递归搜索、星号清单、最近动态、空间与会员信息

### 🧲 离线下载
- 一次加入多个磁力、http(s)、ed2k 链接并指定文件夹（不存在会自动创建）
- 查看下载中、失败、已完成的任务，并可重试失败的任务

### 📁 文件操作与分享
- 创建（可一次多层）、搬移、复制、改名、移到垃圾桶、从垃圾桶救回
- 取得直接下载链接与串流链接、创建分享链接（可加提取码和期限）
- 预览别人的分享链接、转存到自己的云盘

<details>
<summary><b>📋 完整工具清单（26 个）</b></summary>

| 分类 | 工具 | 说明 |
|---|---|---|
| 浏览 | `pikpak_list` | 列出文件夹，可排序、筛选 |
| | `pikpak_file_info` | 文件详细信息 |
| | `pikpak_search` | 关键字＋类型递归搜索 |
| | `pikpak_starred` / `pikpak_star` | 星号清单／加或取消星号 |
| | `pikpak_recent` | 最近动态 |
| | `pikpak_quota` | 空间、会员、流量 |
| 体检 | `pikpak_folder_overview` | 文件夹总览 |
| | `pikpak_largest_files` | 大文件排行 |
| | `pikpak_find_duplicates` | 找重复文件 |
| 整理 | `pikpak_organize` | 自动归档（先预览再执行） |
| | `pikpak_batch_rename` | 批量改名（先预览再执行） |
| | `pikpak_remove_empty_folders` | 清除空文件夹（先预览再执行） |
| 离线下载 | `pikpak_offline_download` | 添加任务（可多个） |
| | `pikpak_offline_tasks` / `pikpak_retry_task` | 查看／重试任务 |
| 文件 | `pikpak_create_folder` `pikpak_move` `pikpak_copy` `pikpak_rename` | 创建、搬移、复制、改名 |
| | `pikpak_trash` / `pikpak_restore` | 移到垃圾桶／救回 |
| 分享 | `pikpak_download_link` | 下载与串流链接 |
| | `pikpak_share` | 创建分享 |
| | `pikpak_share_preview` / `pikpak_save_share` | 预览、转存别人的分享 |

另外附两个 prompt（支持的客户端可以当快捷指令）：**整理 PikPak 文件夹**、**清理 PikPak 空间**。
</details>

### 🧹 更聪明的找重复（v1.3 新增）
- 内容完全相同的文件夹（如 `合集`、`合集(1)`、`合集(2)`）直接列成一组，里面的文件不再重复列出。
- 哈希与大小都相同才算重复；保留最早上传的，同一批存进来的则保留没有「(1)」「copy」标记的原版。
- 大网盘分批扫描：用同样参数再调用一次就接着扫，直到 `truncated` 为 false。

### 🔑 个人访问令牌（v1.2 新增）
- 把 PikPak 网页「已连接应用 → 创建个人访问令牌」得到的令牌填进 `PIKPAK_TOKEN`，不需要密码，Google／Apple 登录的账号也能用；优先于 `PIKPAK_USERNAME` / `PIKPAK_PASSWORD`。
- `pikpak_status` 会显示当前登录方式、令牌到期时间和可用功能。

### 🌐 WebDAV（v1.1 新增）
- `pikpak_upload` / `pikpak_download`：电脑 ⇄ PikPak 上传下载（可整个文件夹）
- `pikpak_mount`：挂载成磁盘（Windows `net use` 或 rclone）
- `pikpak_stream`：给 PotPlayer／VLC／Infuse 的固定串流网址，或存成本机 `.m3u` 播放列表
- 只用 WebDAV 账密：只填 `PIKPAK_WEBDAV_URL`、`PIKPAK_WEBDAV_USERNAME`、`PIKPAK_WEBDAV_PASSWORD`（PikPak App 的 WebDAV 页面），浏览、建文件夹、移动、复制、改名会改走 WebDAV，不需要主账号密码；空间、离线下载、分享、搜索仍需主账号。
- 工具输出不会包含密码，只有你存到本机的播放列表会含密码。

---

## 🛡️ 安全设计

把云盘交给 AI 操作，安全最重要：

- **大量变更一律先预览**：归档、批量改名、清空文件夹第一次只会返回预览和一组 `plan_id`，你同意后才会执行。预览之后如果文件有变动，`plan_id` 会对不上，就拒绝执行。
- **不提供永久删除**：只会移到垃圾桶，都可以救回。也没有清空垃圾桶的功能。
- **不会撞名覆盖**：目的地已有同名文件就跳过，并在预览中列出。
- **不存密码**：只缓存登录 token（`~/.pikpak-mcp/session.json`，权限 600），也能避免频繁登录触发风控。
- **限流保护**：扫描之间会自动间隔，批量操作每次最多 100 个。
- **删除和分享类工具会标记为 destructive**，Claude 会先问过你才执行。

---

## 🚀 安装与设置（约 3 分钟）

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

### 2. 加到 Claude 桌面 App

打开配置文件（Claude 桌面 App →「设置」→「开发者」→「编辑配置」）：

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
        "PIKPAK_USERNAME": "你的 PikPak 账号（email 或手机）",
        "PIKPAK_PASSWORD": "你的 PikPak 密码"
      }
    }
  }
}
```

### 3. 重开 Claude

**完全关闭**再重新打开 Claude 桌面 App，在对话框的工具菜单看到 `pikpak` 就成功了。试着说：「我的 PikPak 还剩多少空间？」

<details>
<summary><b>使用 Claude Code</b></summary>

```bash
claude mcp add pikpak \
  -e PIKPAK_USERNAME=你的账号 -e PIKPAK_PASSWORD=你的密码 \
  -- uvx --from git+https://github.com/Morris0120/pikpak-mcp pikpak-mcp
```
</details>

<details>
<summary><b>不用 uv、改用本机文件夹或 pip</b></summary>

先 `git clone https://github.com/Morris0120/pikpak-mcp`，然后：

```json
"pikpak": {
  "command": "uv",
  "args": ["run", "--directory", "C:\\path\\to\\pikpak-mcp", "pikpak_mcp.py"],
  "env": { "PIKPAK_USERNAME": "...", "PIKPAK_PASSWORD": "..." }
}
```

或是 `pip install git+https://github.com/Morris0120/pikpak-mcp`，再把 `command` 设成 `pikpak-mcp`（找不到的话填完整路径）。
</details>

### 环境变量

| 变量 | 必填 | 说明 |
|---|:---:|---|
| `PIKPAK_USERNAME` | ✅ | PikPak 账号（email、手机或用户名） |
| `PIKPAK_PASSWORD` | ✅ | PikPak 密码 |
| `PIKPAK_PROXY` | | 代理，例如 `http://127.0.0.1:7890`、`socks5://127.0.0.1:1080` |
| `PIKPAK_SESSION_FILE` | | token 缓存位置，默认 `~/.pikpak-mcp/session.json` |
| `PIKPAK_THROTTLE` | | 扫描间隔秒数，默认 `0.15`，被限流时可调高 |
| `PIKPAK_MAX_FOLDERS` | | 单次扫描最多几个文件夹，默认 `500` |
| `PIKPAK_LOG_LEVEL` | | `DEBUG` / `INFO` / `WARNING`（默认） |

---

## 💬 对话示例

> **你**：/下载 好乱，帮我整理一下
>
> **Claude**：我先看了一下，/下载 里有 342 个文件、共 186 GB，其中视频占 92%。最占空间的是「旧的」文件夹（48 GB），另外找到 6 组重复文件，可以省 21 GB。
>
> 按类型归档的话，会这样搬：
> - 视频 → /下载/影片（214 个）
> - 字幕 → /下载/字幕（63 个）
> - 压缩包 → /下载/壓縮檔（18 个）
> - ⋯⋯
>
> 有 2 个文件因为目的地已有同名文件，所以会跳过。要照这样执行吗？
>
> **你**：好
>
> **Claude**：完成，已搬移 340 个文件。要不要顺便把文件名里的网站广告清掉？

---

## 🗃️ 归档规则

| 类别 | 实际创建的文件夹名 | 扩展名 |
|---|---|---|
| 视频 | `影片` | mp4 mkv avi mov wmv flv webm m4v ts m2ts rmvb rm mpg mpeg 3gp vob |
| 音乐 | `音樂` | mp3 flac wav aac m4a ogg wma ape opus alac dsf dff |
| 图片 | `圖片` | jpg jpeg png gif webp bmp heic heif tif tiff svg raw cr2 cr3 nef arw dng psd |
| 文档 | `文件` | pdf doc docx xls xlsx ppt pptx txt md csv odt ods odp rtf pages numbers key |
| 电子书 | `電子書` | epub mobi azw azw3 djvu fb2 cbz cbr |
| 字幕 | `字幕` | srt ass ssa vtt sub idx sup |
| 压缩包 | `壓縮檔` | zip rar 7z tar gz tgz bz2 xz zst iso img |
| 安装包 | `安裝檔` | exe msi dmg pkg apk ipa deb rpm appimage xapk |
| 种子 | `種子` | torrent |
| 其他 | `其他` | 以上都不是 |

文件名清理（`clean` 模式）会移除含网址或推广字样的括号标签（如 `【www.xxx.com】`、`[电影天堂…]`）、开头结尾的网址和 `@账号`，并整理多余的空白与点。字幕组标签（如 `[SubsPlease]`）和 `(1080p)` 这类信息则会保留。

---

## ❓ 常见问题

<details>
<summary><b>出现 <code>spawn uvx ENOENT</code>？</b></summary>

代表 Claude 找不到 uvx。在终端机执行 `where uvx`（Windows）或 `which uvx`（macOS／Linux），把查到的完整路径填进 `command`。
</details>

<details>
<summary><b>登录失败或要求验证码？</b></summary>

先确认账号密码正确，并且能在网页版登录。如果是因为短时间内操作太频繁被 PikPak 风控，请等一阵子，并把 `PIKPAK_THROTTLE` 调高（例如 `0.5`）。在部分地区网络不稳时，可以设置 `PIKPAK_PROXY`。
</details>

<details>
<summary><b>我的密码安全吗？</b></summary>

密码只存在你自己电脑的 Claude 配置文件里，pikpak-mcp 本身不会把它写到任何地方，也不会传给 PikPak 以外的服务器。请不要把配置文件分享给别人。
</details>

<details>
<summary><b>可以用在 Claude 以外的工具吗？</b></summary>

可以。任何支持 MCP stdio 的客户端（Cursor、Cline、Continue 等）都能用，设置方式大同小异。
</details>

---

## ⚠️ 注意事项

- 本项目使用社区维护的非官方 [PikPakAPI](https://github.com/Quan666/PikPakAPI)，**与 PikPak 官方无关**。PikPak 改版时可能暂时失效。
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
pytest -q   # 测试用模拟的云盘，不需要真的账号
```

- 📣 觉得好用的话，分享给同样被 PikPak 文件淹没的朋友吧！

---

<div align="center">

## ⭐ 如果这个项目对你有帮助，请帮忙点个 Star ⭐！

你的星星是我持续维护和加新功能最大的动力 🙏

[![Star History Chart](https://api.star-history.com/svg?repos=Morris0120/pikpak-mcp&type=Date)](https://star-history.com/#Morris0120/pikpak-mcp&Date)

授权：[GPL-3.0](LICENSE)（因为依赖的 PikPakAPI 采用 GPL-3.0）

</div>
