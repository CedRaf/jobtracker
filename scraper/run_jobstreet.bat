@echo off
rem Runs the JobStreet scraper on this PC. Windows Task Scheduler starts it at
rem 11:00 and 15:00; double-click it for a manual run.
rem JobStreet needs a visible Chromium window (Cloudflare blocks headless and
rem GitHub Actions), so the task must run only while you are logged on.
rem Setup: docs\JOBSTREET_LOCAL_SETUP.md

cd /d "%~dp0"
if not exist logs mkdir logs
echo. >> logs\task.log
echo [%date% %time%] run_jobstreet.bat started >> logs\task.log
"..\.venv\Scripts\python.exe" scraper.py %* >> logs\task.log 2>&1
set RC=%errorlevel%
echo [%date% %time%] finished with exit code %RC% >> logs\task.log
exit /b %RC%
