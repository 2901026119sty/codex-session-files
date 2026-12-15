"""Install from a local copy. Never copy .git, user data or cache into Codex."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
import tomllib

SRC = Path(__file__).resolve().parent
MARKET = "session-files-local"
ID = "session-files@" + MARKET
MANIFEST = ".codex-plugin/plugin.json"
FILES = [MANIFEST, "server.py", "scanner.py", "viewer.py", "thumbs.py",
         "panel.html", "find-chat.ps1", "LICENSE"]
LOCAL = Path(os.environ["LOCALAPPDATA"])
HOME = Path(os.environ.get("CODEX_HOME") or Path.home()/".codex")
BASE = LOCAL / "CodexSessionFiles"
LIB = BASE / "library"
DEST = LIB / "plugins/session-files"
PY = BASE / "venv/Scripts/python.exe"


def run(args, timeout=45):
    return subprocess.run(args, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout)


def find_cli():
    # Older desktop builds do not put the CLI on the user PATH.
    local_bins = LOCAL / "OpenAI/Codex/bin"
    paths = [shutil.which("codex.exe"), *sorted(local_bins.glob("*/codex.exe"),
             key=lambda f: f.stat().st_mtime, reverse=True),
             Path.home()/".codex/.sandbox-bin/codex.exe", shutil.which("codex.cmd")]
    ps = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    try:
        cmd = "(Get-AppxPackage OpenAI.Codex).InstallLocation"
        for loc in run([ps, "-NoProfile", "-NonInteractive", "-Command", cmd], 8).stdout.splitlines():
            if Path(loc).is_absolute():
                paths.append(Path(loc) / "app/resources/codex.exe")
    except (OSError, subprocess.TimeoutExpired):
        pass
    for path in paths:
        if not path or not Path(path).is_file():
            continue
        try:
            if all(run([path, "plugin", *sub, "--help"], 10).returncode == 0
                   for sub in [["marketplace","add"], ["add"], ["list"]]):
                return str(path)
        except (OSError, subprocess.TimeoutExpired):
            continue
    return None



def save(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")


def prepare_python():
    if not PY.exists():
        result = run([sys.executable, "-m", "venv", str(BASE/"venv")], 120)
        if result.returncode:
            raise ValueError("P01 无法创建虚拟环境。检查磁盘空间、目录权限及 Python 的 venv 组件。")
    if run([PY, "-c", "import sys;sys.exit(0 if sys.version_info >= (3,11) else 1)"]).returncode:
        raise ValueError("P01 原虚拟环境损坏。请关闭桌面端，将安装目录下的 venv 文件夹改名后重试。")
    check = [PY, "-c", "from PIL import Image;import openpyxl,pypdfium2,resvg_py"]
    installed = BASE / "installed-requirements.txt"
    req = SRC / "requirements.txt"
    complete = installed.exists() and installed.read_bytes() == req.read_bytes()
    if complete and run(check).returncode == 0:
        return True
    try:
        result = run([PY,"-m","pip","install","--disable-pip-version-check","--only-binary=:all:",
                      "--timeout","20","--retries","1","-r",req], 240)
        if result.returncode == 0 and run(check).returncode == 0:
            shutil.copyfile(req, installed)
            return True
    except subprocess.TimeoutExpired:
        pass
    print("P02 预览依赖未装全。继续安装基础功能。检查网络和 PyPI 后重新双击 Install.cmd 修复。")
    return False


def install(cli):
    descriptor = json.loads((SRC/MANIFEST).read_text(encoding="utf8"))
    version = descriptor["version"]
    if not all((SRC/f).is_file() for f in FILES + ["requirements.txt"]):
        raise ValueError("I01 安装文件不全。请完整解压 ZIP 后再双击 Install.cmd。")
    print("[2/4] 准备独立 Python 环境和预览组件，首次下载可能需要几分钟。")
    if cli:
        full = prepare_python()
    else:
        full = False
        if not PY.exists() and run([sys.executable, "-m", "venv", str(BASE/"venv")], 120).returncode:
            raise ValueError("P01 创建 Python 环境失败。请检查磁盘空间和 venv 组件。")
    print("[3/4] 检查本机服务并准备本地插件市场。")
    DEST.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BASE) as tmp:
        stage = Path(tmp)/"new"
        for f in FILES:
            (stage/f).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(SRC/f,stage/f)
        args = ["-B","-u",str(DEST/"server.py")]
        save(stage/".mcp.json",{"mcpServers":{"session-files":{"command":str(PY),"args":args}}})
        check = subprocess.run([PY,"-B",stage/"server.py"],input=b'{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n',
                               capture_output=True, timeout=20)
        if check.returncode or b"open_session_files" not in check.stdout:
            raise ValueError("I02 本地服务自检失败。请检查 Python 安装及安全软件的拦截记录。")
        meta = LIB/".agents/plugins/marketplace.json"
        save(meta, {"name":MARKET,"interface":{"displayName":"Session Files"},"plugins":[
             {"name":"session-files","source":{"source":"local","path":"./plugins/session-files"},
              "policy":{"installation":"AVAILABLE","authentication":"ON_INSTALL"},"category":"Productivity"}]})

        # Keep a recoverable copy outside the staging directory.
        backup = BASE/("previous-" + uuid.uuid4().hex[:8])
        had_old = DEST.exists()
        if had_old:
            DEST.rename(backup)
        try:
            stage.rename(DEST)
            if not cli:
                print("C01 已准备基础模式文件，尚未注册。没有可用的 Codex CLI。")
                print("若桌面插件菜单支持添加本地市场，请选此目录并启用会话文件：", LIB)
                print("否则请先打开桌面端，或安装支持 plugin 的命令行后重跑 Install.cmd。")
                print("https://developers.openai.com/codex/cli/")
                return
            if MARKET not in settings().get("marketplaces",{}) and run([cli,"plugin","marketplace","add",LIB],90).returncode:
                raise ValueError("C03 注册失败。请检查 Codex 插件策略、同名市场和配置目录权限。")
            print("[4/4] 安装并核对版本。")
            result = run([cli,"plugin","add",ID],120)
            if result.returncode:
                raise ValueError("C04 添加失败。请检查 Codex 设置与网络，退出桌面端后重试。")
            installed = settings().get("plugins",{}).get(ID,{})
            if not installed.get("enabled") or not (HOME/"plugins/cache"/MARKET/"session-files"/version/MANIFEST).is_file():
                raise ValueError("C05 未确认新版启用。请检查插件设置、CODEX_HOME 和组织策略后重试。")
        except Exception:
            if DEST.exists():
                DEST.rename(stage)
            if had_old:
                backup.rename(DEST)
            raise
    print("安装完成 · 会话文件",version,"完整模式" if full else "基础模式")
    print("完全退出桌面端（含托盘）并重启，右侧栏点 ＋ → 会话文件。无需保留解压目录。")


def settings():
    cfg=HOME/"config.toml"
    if not cfg.exists():
        return {}
    try:
        return tomllib.loads(cfg.read_text(encoding="utf-8-sig"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ValueError("C02 无法读取 Codex 配置。请检查配置目录和 config.toml 格式。") from exc


def clear_thumbnails():
    # Only files created by thumbs.py, including interrupted writes.
    versions = HOME/"plugins/cache"/MARKET/"session-files"
    roots = [(BASE, DEST)]
    failed = False
    for base, parent, pattern in [(BASE, BASE, r"previous-[0-9a-f]{8}"),
                                  (HOME, versions, r"\d+(?:\.\d+){2,3}")]:
        try:
            if parent.resolve() != base.parent.resolve()/parent.relative_to(base.parent):
                failed = True
                continue
            if parent.exists():
                roots.extend((base, child) for child in parent.iterdir()
                             if re.fullmatch(pattern, child.name))
        except (OSError, RuntimeError):
            failed = True
    for base, root in roots:
        cache = root/"thumbnails"
        try:
            if not cache.is_dir():
                continue
            if cache.resolve() != base.parent.resolve()/cache.relative_to(base.parent):
                failed = True
                continue
            for entry in cache.iterdir():
                if re.fullmatch(r"[0-9a-f]{64}\.(?:webp|[0-9]+\.tmp)", entry.name):
                    try:
                        if entry.is_file() and not entry.is_symlink():
                            entry.unlink(missing_ok=True)
                    except OSError:
                        failed = True
        except (OSError, RuntimeError):
            failed = True
    if failed:
        raise ValueError("U04 已解除注册，部分缩略图未清理。请完全退出 Codex，检查缓存目录权限或链接后重新运行 Uninstall.cmd。")
    print("已清理插件缩略图缓存。")


def main():
    print("[1/4] 正在检测 Codex 和现有插件…",flush=True)
    cli = find_cli()
    if not cli:
        if "--remove" in sys.argv:
            raise ValueError("U03 未检测到 CLI。请在桌面端插件设置移除会话文件及 session-files-local 市场。")
        if DEST.exists():
            raise ValueError("C01 检测到已有插件。请先恢复可用的 Codex CLI 以安全升级。")
        install(None)
        sys.exit(2)
    print("已找到", cli)
    cfg=settings()
    entries=cfg.get("plugins",{})
    market=cfg.get("marketplaces",{}).get(MARKET)
    if market and Path(market.get("source","").removeprefix("\\\\?\\")).resolve()!=LIB.resolve():
        raise ValueError("C06 市场名称已被其他目录占用。请先核对 codex plugin marketplace list。")
    if "--remove" in sys.argv:
        if ID in entries and run([cli,"plugin","remove",ID]).returncode:
            raise ValueError("U01 移除失败。请关闭 Codex 后重试。")
        if market and run([cli,"plugin","marketplace","remove",MARKET]).returncode:
            raise ValueError("U02 无法移除市场。请检查 codex plugin marketplace list。")
        clear_thumbnails()
        print("已解除本安装器的市场与插件注册。重启桌面端后可按需手动删除",BASE)
        return
    if any(k.startswith("session-files@") and k!=ID and v.get("enabled") for k,v in entries.items()):
        raise ValueError("C07 已有其他来源的会话文件插件。请先停用旧版以避免重复注册。")
    install(cli)


if __name__ == "__main__":
    try:
        main()
    except subprocess.TimeoutExpired:
        print('C09 命令超时，请检查网络和 Codex 版本，重启桌面端后重新运行。')
        sys.exit(1)
    except Exception as e:
        if type(e) is ValueError:
            print(e)
        else:
            print("I03 安装未完成。关闭占用安装目录的程序，检查网络、权限及 CLI 后重试。",type(e).__name__)
        sys.exit(1)
