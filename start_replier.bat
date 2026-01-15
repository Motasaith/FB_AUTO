@echo off
echo Starting Replier Service (Chrome) on Port 8001...

:: Start LocalTunnel in a new window
echo Launching LocalTunnel for Port 8001...
echo ---------------------------------------------------
echo YOUR TUNNEL PASSWORD IS YOUR IP ADDRESS:
curl -s https://loca.lt/mytunnelpassword
echo.
echo ---------------------------------------------------
echo Copy the IP above and paste it into the browser.
echo.
start "Replier Tunnel" cmd /k "npx localtunnel --port 8001"

:: Start Replier API
cd replier
"..\venv\Scripts\python.exe" main.py
pause
