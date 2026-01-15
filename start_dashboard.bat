@echo off
echo Starting Agent-V1 Dashboard...

:: Activate Virtual Environment and Run Streamlit
".\venv\Scripts\streamlit.exe" run "dashboard\ui.py"

pause
