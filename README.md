# 会话文件

Windows 版 Codex 本地插件。在右侧面板点击「＋」并选择「会话文件」，可按会话浏览、筛选和预览文件。

## 工程结构

- `.codex-plugin/plugin.json` 和 `.mcp.json` 分别配置插件入口和本机 MCP 服务。
- `server.py` 处理工具调用，`scanner.py` 从本地 Codex 记录提取文件和聊天定位词。
- `panel.html` 提供侧栏界面，`find-chat.ps1` 通过 Windows UI Automation 操作前台聊天的查找栏。
- `viewer.py` 提供文件预览，`thumbs.py` 按需生成缩略图。缓存位于 `thumbnails/`，不纳入 Git。

## 本机环境与迁移

当前使用 Windows、Python 3.13 和 PowerShell 7。Python 依赖包括 Pillow、PyMuPDF 和 openpyxl。
迁移到其他目录或电脑时，请更新 `.mcp.json` 中 Python 和 server.py 的绝对路径，并在对应的本地插件市场注册此目录。
插件市场配置位于本仓库之外。会话记录、原始附件和生成的文件无需复制进工程。

## 版本检查

使用 `git status` 查看改动，使用 `git log --oneline --decorate` 查看提交和版本标签。
初始版本为 `v1.3.1`。修改后可检查文件筛选、缩略图、预览、本地定位及聊天查找是否正常。
