# Codex Session Files · 会话文件

在 **Windows 版 Codex 桌面端**的右侧栏，按聊天找回你和 Codex 用过的文件。看缩略图认出想要的图片，筛出改动过的文档和代码，再回到生成它们的那段对话。

**[什么时候用](#什么时候用) · [如何使用](#如何使用) · [安装](#安装) · [English](#english)**

## 为什么做这个插件

我用 Codex 做产品设计时，一段聊天里会陆续出现手绘草图、平面图、剖面图、SVG 矢量源文件、Markdown 需求书，还有生成这些文件的脚本。改了几轮方案之后，我常常记得某张图的样子，记得是在哪段对话里做的，却想不起文件名，也不记得保存到了哪里。

比如我想取回之前那张平面图的**可编辑矢量源文件**。翻聊天时，最容易看到的是 PNG 预览。搜 `plan.svg` 又可能一无所获，因为回复中显示的链接叫「平面图 SVG 矢量源文件」。去资源管理器里搜同名文件，还得分辨哪个目录对应哪一版设计。

我以前在另一个 AI 工具中用过自己做的会话文件面板。换到 Codex 后，我也想要一个能随时点开、按对话整理文件的侧栏。没有找到同时符合这些需求的现成插件，于是做了这个项目。

## 什么时候用

| 如果你遇到过这样的情况 | 可以怎么找 |
| --- | --- |
| 「刚才 Codex 生成的图片保存在哪里了？」 | 选对应会话 → 图片 → 看缩略图 → 点「本地」打开所在目录。 |
| 「图我认识，但微信截图和剪贴板图片的名字都是一长串字符。」 | 先看缩略图，再从「聊天」尝试查找附件旁的提问。 |
| 「同一张图有 PNG 和 SVG，我想继续改矢量稿。」 | 搜 `.svg` 或输入多个路径片段，例如 `layout svg`，结合父目录分辨不同版本。 |
| 「只想看交付物，不想在一堆 JSON 和脚本里翻。」 | 用「前端」看图片、文档等产物；用「后端」集中看代码和配置。 |
| 「让 Agent 改完项目后，想看看它动过哪些文件。」 | 用「改动过」查看记录里识别出的写入、修改和删除，再用 Git diff 核实实际变化。 |
| 「那次为什么要改这张图？当时讨论了什么？」 | 点「聊天」，插件会尝试用链接文字、附近的标题或正文在当前聊天中查找。 |
| 「两个聊天共用一个项目文件夹，怎么分辨各自处理过什么？」 | 切换会话查看各自日志里出现过的文件。相同文件可以出现在多个会话中。 |

## 如何使用

1. 安装后，在 Codex 桌面端展开右侧栏，点 **＋ → 会话文件**。不必先给模型发消息。
2. 确认面板顶部选中了目标会话。如果没有自动对应，手动选择。按文件名、扩展名或路径搜索，也可以组合分类和搜索词。
3. 点击文件名或缩略图，在插件内预览。返回列表时继续沿用原来的筛选条件。新文件没出现时点「刷新」。
4. **本地** 在资源管理器中定位文件；**复制** 复制完整路径；**聊天** 尝试切回文件出现的上下文。用聊天定位前请先打开对应会话，并保持窗口在前台。

### 先了解这几个边界

- 插件读取本机 Codex 的会话索引和日志。普通 ChatGPT 网页聊天、其他电脑上的文件和纯云端会话不在支持范围内。此项目是社区插件，与 OpenAI 官方无隶属关系。
- 列表反映日志里能推断出的路径。脚本间接生成的文件可能漏掉；命令输出里提到的路径也可能被列出。轮次和操作标签仅供参考。
- **预览显示磁盘上当前的文件。** 如果旧稿已经被同名覆盖，插件不能还原旧内容。重要版本请用 Git 或单独存档。
- 聊天定位使用桌面端的查找功能，可能落在相邻段落。只出现在后台工具里的文件可能没有可点击的消息链接。点击文件默认在插件内预览，原生查看器取决于聊天里是否有可用链接。

## English

**Codex Session Files** is a community plugin for OpenAI Codex Desktop on Windows. It adds a per-chat file browser to the right sidebar. Use it when you remember the conversation or what an image looked like, but have forgotten the filename or output folder.

- **Where did Codex save my generated files?** Select a local session, browse image thumbnails, and reveal a file in Windows Explorer or copy its path.
- **Which files did the agent change?** Filter inferred writes, edits and deletions, then verify changes in Git. Search by path or extension to separate deliverables from scripts and JSON.
- **How do I find the original message?** Open the matching chat and use the chat lookup action. It tries visible link labels and nearby text when a filename is absent from the rendered conversation.
- **Can I recover an earlier version?** The panel previews current files on disk. It cannot restore deleted or overwritten files. Session records are incomplete and may include incidental path mentions.

Requires local Codex session history and a desktop build with MCP Apps sidebar support. Open the right sidebar, select **+ → 会话文件**, then pick a session. The panel uses Chinese labels. See the [Windows setup steps](#安装) below.

**v1.3.1 是面向 Windows 的源码版。** 仓库内的 `.mcp.json` 保留了开发机绝对路径。不要直接启用原配置，也不用创建同名 Windows 用户。下面的步骤会改写安装副本，并生成仓库外的本地市场配置。

## 安装

1. 准备 Windows x64、[Python 3.13](https://www.python.org/downloads/windows/)、PowerShell 7，以及支持插件侧栏的 Codex 桌面端和 [Codex CLI](https://developers.openai.com/codex/cli/)。确保终端能运行 `python --version`、`codex plugin add --help` 和 `codex plugin marketplace add --help`。测试 CLI 为 0.174.0-alpha.17。请先在桌面端创建一条本地聊天。
2. 在普通用户的 PowerShell 7 窗口检查并运行下方命令。它会下载[固定版本源码](https://github.com/2901026119sty/codex-session-files/archive/5704be2ffeb519a7f1c3c16154651e5d593594dd.zip)，在当前用户的 `%LOCALAPPDATA%\CodexSessionFiles` 创建虚拟环境和本地市场，安装依赖并注册插件。需能访问 GitHub 和 PyPI。已有同名插件的用户请避免重复启用。

```powershell
$ErrorActionPreference='Stop'
$lib=Join-Path $env:LOCALAPPDATA 'CodexSessionFiles\library'
$plug=Join-Path $lib 'plugins\session-files'
$venv=Join-Path $env:LOCALAPPDATA 'CodexSessionFiles\venv'
$py=Join-Path $venv 'Scripts\python.exe'
if (Test-Path $plug) { throw '目标目录已存在，请先确认先前安装情况' }
Get-Command codex,python | Select-Object Source
python -c "import sys; assert sys.version_info[:2]==(3,13), '请先切换到 Python 3.13'"
if ($LASTEXITCODE) { throw '请检查 Python' }
$zip=Join-Path $env:TEMP ("session-files-"+[guid]::NewGuid()+".zip")
Invoke-WebRequest -UseBasicParsing 'https://github.com/2901026119sty/codex-session-files/archive/5704be2ffeb519a7f1c3c16154651e5d593594dd.zip' -OutFile $zip
$stage=Join-Path $env:TEMP ("session-files-"+[guid]::NewGuid())
Expand-Archive -LiteralPath $zip -DestinationPath $stage
$folder=Get-ChildItem -LiteralPath $stage -Directory | Select-Object -First 1
if (!$folder -or !(Test-Path (Join-Path $folder.FullName 'server.py'))) { throw '压缩包无效' }
python -m venv "$venv"
if ($LASTEXITCODE) { throw '创建虚拟环境失败' }
& $py -m pip install --only-binary=:all: Pillow==13.0.0 PyMuPDF==2.2 openpyxl==3.1.5
if ($LASTEXITCODE) { throw '依赖安装失败' }
New-Item -ItemType Directory -Force -Path (Split-Path $plug) | Out-Null
Copy-Item -LiteralPath $folder.FullName -Destination $plug -Recurse -Force
$cfg=Join-Path $plug '.mcp.json'
$m=Get-Content -LiteralPath $cfg -Raw -Encoding UTF8 | ConvertFrom-Json
$m.mcpServers.'session-files'.command=$py
$m.mcpServers.'session-files'.args=@('-B','-u',(Join-Path $plug 'server.py'))
$utf8=[Text.UTF8Encoding]::new($false)
[IO.File]::WriteAllText($cfg,($m | ConvertTo-Json -Depth 8),$utf8)
$meta=Join-Path $lib '.agents\plugins'
New-Item -ItemType Directory -Force -Path $meta | Out-Null
$json='{"name":"session-files-local","interface":{"displayName":"Session Files"},"plugins":[{"name":"session-files","source":{"source":"local","path":"./plugins/session-files"},"policy":{"installation":"AVAILABLE","authentication":"ON_INSTALL"},"category":"Productivity"}]}'
[IO.File]::WriteAllText((Join-Path $meta 'marketplace.json'),$json,$utf8)
codex plugin marketplace add "$lib"
if ($LASTEXITCODE) { throw '注册失败' }
codex plugin add session-files@session-files-local
if ($LASTEXITCODE) { throw '安装失败' }
```

3. 完全退出桌面端（包括系统托盘）并重新启动，在右侧栏点 **＋ → 会话文件**。按需选择本地会话，点击文件名预览。「本地」打开所在目录，「聊天」尝试查找对应文字。
4. 卸载时在同一 Codex 配置环境中依次运行以下两条命令。插件源文件、虚拟环境和缓存仍保留在上述安装目录，确认无需保留后可自行移除。不要删除整个 `.codex` 目录。

```powershell
codex plugin remove session-files@session-files-local
codex plugin marketplace remove session-files-local
```

## 兼容性和排错

| 现象 | 检查项 |
| --- | --- |
| 插件无入口或连接关闭 | 检查 CLI 与桌面端是否使用同一 CODEX_HOME、桌面版是否支持 MCP Apps 侧栏、安装目录是否移动。Pillow 是启动依赖，缺失时整个服务无法启动。 |
| 报错 max() iterable argument is empty | 找不到本地 state_*.sqlite。请先生成本地聊天记录，检查 CODEX_HOME。不要手工创建空数据库。 |
| 列表为空或会话读取失败 | 依赖 Codex 内部 SQLite 表、字段和 JSONL 日志。缺失、锁定、格式变化及云端会话都可能导致失败。不显示已归档会话和子代理会话。 |
| 图片无缩略图 | 需要源文件仍在原位置，安装目录可写；缓存首次使用时自动创建。受损、过大、正在保存的图片可能无法解码。缺少 PyMuPDF 时 SVG 和 PDF 无法预览。 |
| 部分文件找不到或分类有误 | 文件由日志文本推断，无法保证完整和准确。目录补扫只覆盖部分位置。生成过但未记录路径、脚本间接写入等操作可能漏掉。同名文件和命令文本也可能误判。 |
| 聊天定位失败 | 依赖 Windows UI 自动化、桌面端窗口标题、控件名称和 Ctrl+F。请先切到目标会话并让窗口保持前台。重名会话、界面语言、快捷键、脚本策略可能影响定位。可手动搜索提示词。 |
| 打开大文件时卡顿 | 日志更新后可能整份重扫。文本只显示前 180 KB，Office 预览主要提取文本和工作表片段，依赖 openpyxl 读取 XLSX。 |

## 数据和权限

- 服务通过本机 stdio MCP 工作，读取当前 Codex 配置下的会话索引、日志与其中引用的文件。界面可能展示其他会话的标题、路径和消息片段。文件可位于项目外；只在可信本地环境使用。不要预览不可信文件。
- 代码没有主动请求模型或上传日志的逻辑。模型可见的工具 `open_session_files` 只打开面板。列表和文件操作声明为 [app-only](https://apps.extensions.modelcontextprotocol.io/api/documents/overview.html)，由宿主转发。该声明不能替代文件访问权限控制。工具发现开销及宿主处理方式因客户端版本而异。
- 图片缓存在插件目录 `thumbnails/`，文件名为散列，内容仍可查看。源文件删除后副本可能留存。关闭插件后可清理此目录。不要把自己的缓存、日志或修改后的本机配置提交到公开仓库。

## 许可

本仓库原创源码采用 [MIT](LICENSE)。第三方依赖按各自许可证提供；[PyMuPDF](https://pymupdf.readthedocs.io/en/latest/faq/index.html) 采用 AGPL 或商业许可。打包、分发或用于闭源产品前须单独评估相关义务。

