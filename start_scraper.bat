@echo off
echo Starting Scraper Service (Firefox) + Ngrok...

:: Set Ngrok Path
set NGROK_EXE=C:\Users\saith\AppData\Local\Microsoft\WinGet\Packages\Ngrok.Ngrok_Microsoft.Winget.Source_8wekyb3d8bbwe\ngrok.exe

echo Launching Ngrok Tunnel on port 8000...
start "Ngrok Scraper" "%NGROK_EXE%" http 8000

:: Wait for Ngrok
timeout /t 2 /nobreak >nul

echo Starting Scraper API...
cd scraper
"..\venv\Scripts\python.exe" main.py
pause
