@echo off
REM NewsBot 2.0 - start the local web app (Windows). Double-click, or run from this folder.
cd /d "%~dp0"
if exist .venv\Scripts\activate.bat call .venv\Scripts\activate.bat
if not exist data\models\newsbot_app\classifier.joblib (
    echo First run: building the app data - about 15-25 minutes, only once.
    python -m app.build_data
    if errorlevel 1 goto failed
)
python -m app.web
goto end
:failed
echo Building the app data failed - see the message above.
:end
pause
