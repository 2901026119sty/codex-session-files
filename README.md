# 会话文件 · Codex Session Files

在 Windows 版 Codex 桌面端的右侧面板里查找本地会话涉及的文件。支持按路径搜索，筛选图片、文档、代码和改动记录，查看缩略图及文件预览，也可在资源管理器定位或在当前聊天中查找。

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

