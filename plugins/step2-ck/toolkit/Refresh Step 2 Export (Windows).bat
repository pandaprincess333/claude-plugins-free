@echo off
REM Double-click to refresh the Step 2 export on Windows. Open Anki first (AnkiConnect add-on 2055492159).
cd /d "%~dp0"
where py >nul 2>nul && (py -3 export_anki_step2.py) || (python export_anki_step2.py)
if errorlevel 1 echo Export failed. Is Anki open with AnkiConnect installed?
pause
