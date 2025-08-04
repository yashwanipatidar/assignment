@echo off
echo Court Data Fetcher - Setup Script
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ first
    pause
    exit /b 1
)

echo Creating virtual environment...
python -m venv venv

echo Activating virtual environment...
call venv\Scripts\activate.bat

echo Installing required packages...
pip install -r requirements.txt

echo Installing Playwright browsers...
playwright install chromium

echo Initializing database...
python init_db.py

echo.
echo Setup completed successfully!
echo.
echo To run the application:
echo 1. run.bat
echo.
echo Or manually:
echo 1. venv\Scripts\activate.bat
echo 2. python app.py
echo.
pause
