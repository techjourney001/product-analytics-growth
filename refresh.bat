@echo off
REM Re-runs the analysis and rewrites output\*.csv so Power BI picks up fresh data.
REM Used by Windows Task Scheduler for the scheduled refresh (see GUIDE).
cd /d "%~dp0"
call .venv\Scripts\activate.bat
python -m src.run_pipeline --skip-generate > output\last_refresh.log 2>&1
