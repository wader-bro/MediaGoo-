@echo off
chcp 65001 >nul
title MediaGo Bot
cd /d "%~dp0"

echo.
echo   ==============================
echo      MediaGo Bot ishga tushmoqda
echo   ==============================
echo.

if not exist ".env" (
    echo   [!] .env fayli topilmadi.
    echo       .env.example dan nusxa oling va BOT_TOKEN ni yozing:
    echo.
    echo       copy .env.example .env
    echo.
    pause
    exit /b 1
)

if not exist "assets\intro.mp4" (
    echo   [i] Assetlar topilmadi, yaratilmoqda...
    python tools\make_assets.py
    echo.
)

python bot.py
pause
