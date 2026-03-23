@echo off
echo ===================================================
echo     STARTING FORKLIFTS DIRECTORY APPLICATION
echo ===================================================

cd backend

if not exist "venv" (
    echo [INFO] Creating virtual environment...
    python -m venv venv
    call venv\Scripts\activate.bat
    echo [INFO] Installing dependencies...
    pip install fastapi[all] sqlalchemy uvicorn pydantic
) else (
    call venv\Scripts\activate.bat
)

echo.
echo [INFO] Starting FastAPI server...
echo [INFO] The application will be available at: http://127.0.0.1:8000
echo.
python main.py
pause
