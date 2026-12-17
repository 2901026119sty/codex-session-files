# Codex Session Files · Codex 会话文件管理器

想找回 Codex 生成的文件，或从一张图跳回当时的聊天记录？这款 **Windows 版 Codex 桌面插件**在右侧栏按会话建立文件索引。你可以检索文件名和路径、看图片缩略图、预览文档和代码，也能筛出 Agent 改动过的文件。

**File search, preview and chat navigation for OpenAI Codex Desktop on Windows.** Browse generated files and other artifacts by session, spot images in a thumbnail gallery and review file changes. Use the sidebar to reveal a file in Windows File Explorer or search the conversation for the original message.

**[什么时候用](#什么时候用) · [如何使用](#如何使用) · [安装](#在-windows-上安装) · [English](#english)**

**[下载 Windows 安装包](https://github.com/2901026119sty/codex-session-files/releases/latest)** · 在 Assets 中选择带 Windows 的 ZIP，完整解压后双击 **Install.cmd**。升级同样操作。请先看下方环境要求。

## 在真实项目里怎么找文件

- **刚启动，右侧加号里没有入口？** 实际使用中有时需要等约 20 秒。等桌面端加载后关掉菜单再点一次「＋」。如果一直没有，检查插件是否启用，再看下方安装提示。20 秒是一次使用经验，具体时间因环境而异。
- **旧聊天里的图片打不开了？** 选中那次会话，切到「图片」，通过缩略图认图，点「本地」在资源管理器选中文件。即使原聊天已无法预览，只要本机记录能指向仍在原处的文件，就可以从这里继续用。文件被覆盖时看到的是当前版本。
- **明明列表里有图，聊天却搜到 0 个结果？** 比如让 Codex 从一批参考图中选图，文件名可能只在工具输出中出现。从 1.4.2.1 起，点「聊天」会优先尝试已知轮次的正文，未命中时尝试文件相关文字及前后轮次。每批最多 9 个搜索词，再点可继续。匹配相邻轮次时面板会提示查找方向。遇到自动定位失败，可复制线索手动查找。如果长聊天尚未载入旧消息，先加载那一段再试。轮次依据本地任务记录推算，重复文字、折叠内容和纯目录发现的文件无法保证精确定位。
- **改名或移动过？** 能识别的附件及绝对路径回复链接会保留旧路径并标为「已缺失」。仍可尝试查找聊天。工具输出中的散落路径可能被忽略，插件不扫描整块硬盘追踪文件。

## 为什么做这个插件

我用 Codex 做产品设计时，一段聊天里会陆续出现手绘草图、平面图、剖面图、SVG 矢量源文件、Markdown 需求书，还有生成这些文件的脚本。改了几轮方案之后，我常常记得某张图的样子，记得是在哪段对话里做的，却想不起文件名，也不记得保存到了哪里。

比如我想取回之前那张平面图的**可编辑矢量源文件**。翻聊天时，最容易看到的是 PNG 预览。搜 `plan.svg` 又可能一无所获，因为回复中显示的链接叫「平面图 SVG 矢量源文件」。去资源管理器里搜同名文件，还得分辨哪个目录对应哪一版设计。

我以前在另一个 AI 工具中用过自己做的会话文件面板。换到 Codex 后，我也想要一个能随时点开、按对话整理文件的侧栏。没有找到同时符合这些需求的现成插件，于是做了这个项目。

## 什么时候用

### 常见问题 · 文件检索、预览与聊天定位

| 如果你遇到过这样的情况 | 可以怎么找 |
| --- | --- |
| 「Codex 之前生成的文件保存在哪里？只记得图片长什么样。」 | 选对应会话 → 图片 → 看缩略图 → 点「本地」打开所在目录。 |
| 「图我认识，但微信截图和剪贴板图片的名字都是一长串字符。」 | 先看缩略图，再从「聊天」尝试查找附件旁的提问。 |
| 「同一张图有 PNG 和 SVG，我想继续改矢量稿。」 | 搜 `.svg` 或输入多个路径片段，例如 `layout svg`，结合父目录分辨不同版本。 |
| 「如何只看这个会话的生成产物，过滤掉 JSON 和脚本？」 | 用「前端」看图片、文档等产物；用「后端」集中看代码和配置。 |
| 「让 Agent 改完项目后，想看看它动过哪些文件。」 | 用「改动过」查看记录里识别出的写入、修改和删除，再用 Git diff 核实实际变化。 |
| 「如何从文件跳转到当时的聊天消息？」 | 打开原会话，点文件旁的「聊天」。搜不到文件名时，插件会尝试用同轮问答定位到附近的讨论。 |
| 「两个聊天共用一个项目文件夹，怎么分辨各自处理过什么？」 | 切换会话查看各自日志里出现过的文件。相同文件可以出现在多个会话中。 |

**如何在 Codex Desktop 中预览 PDF、Word、Excel 和 PPT？** 选「文档」，再点文件名。完整安装后可查看 PDF 页面、Word（DOCX）和 PowerPoint（PPTX）的文字，以及 Excel（XLSX）的表格片段。Office 预览不保留完整排版。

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

[Download the Windows ZIP](https://github.com/2901026119sty/codex-session-files/releases/latest), extract it and run **Install.cmd**. After restarting Codex, allow time for sidebar discovery (about 20 seconds in one setup), then reopen **+**. If an old chat preview stops working, **本地** reveals the original file when it still exists. If a filename appeared only in tool output, **聊天** tries text from the same turn after a zero-result search. This can locate the discussion even when no file link is visible. It depends on loaded history and does not recover deleted files.


### FAQ · Using the sidebar file manager

This community plugin builds a per-chat file index from local Codex session logs. It can find a path mentioned in a tool result even if the filename never appeared in the visible transcript.

- **Where did Codex save my generated files?** Select a local session, browse image thumbnails, and reveal a file in Windows Explorer or copy its path.
- **How can I browse artifacts from Codex sessions?** Pick a conversation and filter by images or documents. File preview supports PDF pages, Word and PowerPoint text, Excel cell data and source code. Office previews are partial.
- **Which files did the agent change?** Filter inferred writes, edits and deletions, then verify changes in Git. Search by path or extension to separate deliverables from scripts and JSON.
- **Can I jump to a message from a file in my Codex chat history?** Open the matching chat and use the chat lookup action. It tries visible link labels and nearby text when a filename is absent from the rendered conversation.
- **Can I recover an earlier version?** The panel previews current files on disk. It cannot restore deleted or overwritten files. Session records are incomplete and may include incidental path mentions.

Requires local Codex session history and a desktop build with MCP Apps sidebar support. Open the right sidebar, select **+ → 会话文件**, then pick a session. The panel uses Chinese labels. See the [Windows setup steps](#在-windows-上安装) below.

## 在 Windows 上安装

1. 准备 Windows x64、支持 MCP Apps 侧栏的 Codex 桌面端和 [64 位 Python](https://www.python.org/downloads/windows/)（3.11–3.14，推荐 3.13，安装时勾选加入 PATH）。首次使用请打开桌面端，创建一次本地聊天。不需要 Git、GitHub 账号或 API Key。
2. 下载此版本 ZIP，完整解压到普通用户可访问的目录。确认来源后，双击 **Install.cmd**。请勿在 ZIP 预览窗口内运行，也不需要管理员权限。
3. 安装器检测 Codex 命令行，在当前用户的 `%LOCALAPPDATA%\CodexSessionFiles` 创建虚拟环境、生成本机配置并注册本地插件市场。首次下载预览组件需要访问 PyPI。只在显示安装完成后继续。
4. 保存工作，完全退出桌面端（含托盘）并重启。在右侧栏点 **＋ → 会话文件**，选择本地会话。
5. 更新或修复时解压新版并重新运行 **Install.cmd**。完全退出 Codex 后双击 **Uninstall.cmd**，解除本安装器管理的插件与市场注册并清理缩略图缓存（含旧版备份中的缓存）。原图保留。其余安装文件可按需手动删除。请勿删除 .codex 目录。

### 没有 Codex CLI 怎么办？

[Codex CLI](https://developers.openai.com/codex/cli/) 是终端里的 Codex。安装器只用它管理插件，无需让它执行对话。部分 Windows 桌面版会带这个程序，安装器也会搜索常见目录。桌面版自带的程序不一定在 PATH 中，也不一定支持插件命令。

如果显示 C01，安装器只准备基础模式文件。若桌面端提供本地市场导入入口，可选安装目录下的 library 并启用 session-files。否则先安装或更新官方 CLI，再运行安装器。此时还没有自动注册成功。Windows 本机和 WSL 的 Codex 配置可能不同，请在 Windows 中运行。

### 常见提示

| 提示 | 处理 |
| --- | --- |
| P00 / P01 | 选择 64 位 Python 并安装 venv，检查磁盘空间和安装目录权限。 |
| P02 基础模式 | 仍可搜索、筛选、定位和预览文本。检查 PyPI 网络连接后重跑安装器，无需自行安装到全局 Python。 |
| C02–C06 / C09 | 检查 CLI 是否支持 plugin 命令、组织权限、CODEX_HOME、同名市场和网络。若超时请重启桌面端再试。 |
| C07 | 已启用其他市场的同名插件，请先停用。不要同时启动两个会话文件服务。 |
| C08 | 关闭面板再从右侧 ＋ 打开；如仍断线请重启桌面端，必要时重跑安装器。 |
| D01–D05 | 检查是否有本地对话、对应日志及可读数据库。不要自行新建空数据库。 |
| F01–F06 | 检查原文件、访问权限和可写缓存空间。超大、加密、含外部引用或受损的文件可能无法预览。 |

## 使用限制

- 读取本机 Codex 的 SQLite 和 JSONL 记录。日志按追加增量解析，点击刷新会完整重扫。内部格式变化、脚本间接生成、归档或仅存云端的会话可能导致文件遗漏。文件归属和改动类型仅为推断。
- 「聊天」依赖 Windows UI 自动化、PowerShell、前台窗口与相应语言的查找框。重名会话、界面变化和脚本策略可能导致失败。可用提示词手动 Ctrl+F。「本地」使用资源管理器定位文件。
- 预览是侧栏内的只读视图。文本最多读取 180 KB，Office 以正文或表格片段为主。图片、PDF、SVG 和 XLSX 依赖可选组件。尚未验证所有桌面端版本。

## 数据与权限

面板可能显示不同会话的标题、路径、消息片段及项目外的文件。常见敏感文件名默认过滤，无法覆盖所有私密信息。只在受信任的环境中使用，不要预览来源不明的文件。缩略图在安装副本 thumbnails 中，删除源文件后缓存仍可能存在。从 1.4.1.1 起，运行新版 Uninstall.cmd 成功卸载时会自动清理缩略图。

插件通过本机 stdio MCP 工作，不主动发送请求给模型。仅 open_session_files 声明为模型可见，列表和预览使用 app-only 工具。宿主决定工具加载与上下文开销。

## 开发

运行 `python -B -m unittest` 执行隔离回归测试。安装时动态生成 .mcp.json，不要将本机配置、缓存或日志提交到仓库。源码采用 [MIT](LICENSE)，外部依赖及其底层库遵循各自的许可证。
