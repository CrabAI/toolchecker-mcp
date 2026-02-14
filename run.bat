@echo off
REM ToolChecker MCP Server Runner Script for Windows

echo Starting ToolChecker MCP Server...

REM Check if virtual environment exists
if not exist "venv" (
    echo Virtual environment not found. Creating...
    python -m venv venv
    echo Virtual environment created.
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install/upgrade dependencies
echo Installing dependencies...
pip install -q --upgrade pip
pip install -q -r requirements.txt

REM Check if .env exists
if not exist ".env" (
    echo .env file not found. Copying from .env.example...
    copy .env.example .env
    echo .env file created. Please edit it with your settings.
)

REM Run the server
echo Starting server...
echo Press Ctrl+C to stop
python -m app.main
