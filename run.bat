@echo off
echo Starting Court Data Fetcher...
echo.

REM Activate virtual environment
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
) else (
    echo Virtual environment not found. Please run setup.bat first.
    pause
    exit /b 1
)

REM Start the application
echo Application starting at http://localhost:5000
echo Press Ctrl+C to stop the server
echo.
python app.py

pause
