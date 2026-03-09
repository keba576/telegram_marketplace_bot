@echo off
REM ===============================
REM Telegram Bot Full Setup Script
REM ===============================

echo.
echo 🔹 Step 0: Checking Python installation...
python --version >nul 2>&1
IF %ERRORLEVEL% NEQ 0 (
    echo ❌ Python is not in PATH. Please install Python 3.11.8 and check "Add to PATH"
    pause
    exit /b
)
python --version

echo.
echo 🔹 Step 1: Create virtual environment...
python -m venv venv

echo.
echo 🔹 Step 2: Activate virtual environment...
call venv\Scripts\activate.bat
IF %ERRORLEVEL% NEQ 0 (
    echo ❌ Failed to activate venv
    pause
    exit /b
)

echo.
echo 🔹 Step 3: Upgrade pip...
python -m pip install --upgrade pip

echo.
echo 🔹 Step 4: Install dependencies...
pip install python-telegram-bot==20.5 python-dotenv aiohttp requests

echo.
echo ✅ Setup complete!
echo 🔹 To activate venv in the future, run:
echo call venv\Scripts\activate.bat
echo 🔹 Then run your bot: python bot.py
pause