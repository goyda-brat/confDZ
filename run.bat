@echo off
setlocal
cd /d "%~dp0"
if /i "%~1"=="test" (
    python -X utf8 -m doctest -v tests\tests.txt
) else if "%~1"=="" (
    python -X utf8 src\main.py
) else (
    python -X utf8 src\main.py < "%~1"
)
exit /b %errorlevel%
