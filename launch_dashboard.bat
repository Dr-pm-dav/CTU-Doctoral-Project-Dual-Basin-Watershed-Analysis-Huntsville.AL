@echo off
REM SHAD-RD Dashboard Launcher (Windows)
REM Run from the project root: launch_dashboard.bat

where streamlit >nul 2>&1
IF %ERRORLEVEL% NEQ 0 (
    echo Installing dashboard dependencies...
    pip install -r app\requirements.txt
)

echo.
echo =============================================
echo  SHAD-RD Interactive Dashboard
echo  Open browser to: http://localhost:8501
echo =============================================
echo.

streamlit run app\streamlit_dashboard.py ^
  --server.port 8501 ^
  --browser.gatherUsageStats false
