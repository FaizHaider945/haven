@echo off
title Building Haven installer
cd /d "%~dp0.."
echo Building the Haven installer. This takes about 5 minutes - please keep this window open.
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0build.ps1"
echo.
if exist "dist" (echo Opening the dist folder... & start "" "dist")
echo Press any key to close this window.
pause >nul
