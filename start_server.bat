@echo off
echo Starting Agent-V1 Server + Ngrok Tunnel...

:: Set Ngrok Path (found via winget installation)
set NGROK_EXE=C:\Users\saith\AppData\Local\Microsoft\WinGet\Packages\Ngrok.Ngrok_Microsoft.Winget.Source_8wekyb3d8bbwe\ngrok.exe

echo Launching Ngrok Tunnel on port 8000...
:: Opens ngrok in a new window with title "Ngrok Tunnel"
start "Ngrok Tunnel" "%NGROK_EXE%" http 8000

:: Give ngrok a moment to initialize
timeout /t 2 /nobreak >nul

echo forcing use of ProactorEventLoop via main.py...
".\venv\Scripts\python.exe" main.py
pause
