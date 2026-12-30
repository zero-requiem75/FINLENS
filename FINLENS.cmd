@echo off
setlocal
cd /d "%~dp0"
title FINLENS - Project menu
if not exist ".venv\Scripts\python.exe" (
 echo Put this update in the existing FINLENS folder containing .venv.
 pause
 exit /b 1
)
echo   FINLENS    /    Phase 1
echo.
echo   1   Build clean data from the verified snapshot
echo   2   Check the saved Parquet file against its sources
echo   3   Run the Python and SQL setup test
echo   4   Build and validate the FINLENS database
echo   5   Verify the existing database without rebuilding
echo   6   Explore industry returns and generate the EDA report
echo   7   Compare growth and drawdowns
echo   8   Exit
choice /C 12345678 /N /M "Select 1-8: "
if errorlevel 8 exit /b
if errorlevel 7 goto performance
if errorlevel 6 goto eda
set "action=%errorlevel%"
if %action% GEQ 4 goto db
".venv\Scripts\python.exe" -I "src\pipeline.py" %action%
goto finish
:db
".venv\Scripts\python.exe" -I "src\database.py" %action%
goto finish
:eda
".venv\Scripts\python.exe" -I "src\eda.py"
if errorlevel 1 goto finish
start "" "reports\eda_15\index.html"
goto finish
:performance
".venv\Scripts\python.exe" -I "src\performance.py"
:finish
pause
