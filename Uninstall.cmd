@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
if not exist "setup_windows.py" goto incomplete
for %%V in (3.13 3.12 3.11 3.14) do (
  py -%%V -c "import sys;sys.exit(0 if sys.maxsize>2**32 else 1)" >nul 2>nul
  if not errorlevel 1 (
    py -%%V -X utf8 -B setup_windows.py --remove
    goto done
  )
)
python -c "import sys;sys.exit(0 if (3,11)<=sys.version_info[:2]<=(3,14) and sys.maxsize>2**32 else 1)" >nul 2>nul
if errorlevel 1 goto missing
python -X utf8 -B setup_windows.py --remove
:done
set "rc=%errorlevel%"
if not defined SESSION_FILES_NO_PAUSE pause
exit /b %rc%
:incomplete
echo [I01] 请先解压整个 ZIP，再从解压目录运行此文件。
goto fail
:missing
echo [P00] 需要 64 位 Python 3.11–3.14。建议安装 Python 3.13，勾选 Add Python to PATH 后重试。
echo https://www.python.org/downloads/windows/
:fail
if not defined SESSION_FILES_NO_PAUSE pause
exit /b 1
