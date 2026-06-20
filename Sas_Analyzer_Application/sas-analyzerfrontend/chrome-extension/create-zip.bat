@echo off
echo ================================================
echo   SAS Auto Analyzer - Extension Package Creator
echo ================================================
echo.

REM Check if we're in the right directory
if not exist "manifest.json" (
    echo ERROR: manifest.json not found!
    echo Please run this script from the chrome-extension folder.
    pause
    exit /b 1
)

echo This will create a ZIP file of the Chrome extension
echo that users can download and install.
echo.

REM Create temporary folder for proper ZIP structure
set TEMP_FOLDER=%TEMP%\sas-extension-build
if exist "%TEMP_FOLDER%" rmdir /s /q "%TEMP_FOLDER%"
mkdir "%TEMP_FOLDER%"

REM Copy all files to temp folder (flat structure)
copy manifest.json "%TEMP_FOLDER%\"
copy background.js "%TEMP_FOLDER%\"
copy content.js "%TEMP_FOLDER%\"
copy popup.html "%TEMP_FOLDER%\"
copy popup.js "%TEMP_FOLDER%\"
copy options.html "%TEMP_FOLDER%\"
copy options.js "%TEMP_FOLDER%\"
copy content.css "%TEMP_FOLDER%\"

REM Copy icons if they exist
if exist "icons\icon16.png" (
    echo Including icons in ZIP...
    copy icons\icon16.png "%TEMP_FOLDER%\"
    copy icons\icon48.png "%TEMP_FOLDER%\"
    copy icons\icon128.png "%TEMP_FOLDER%\"
) else (
    echo WARNING: Icons not found. Creating ZIP without icons...
    echo To generate icons, run generate-icons-now.bat
)

REM Create ZIP with flat structure
powershell -command "Compress-Archive -Path '%TEMP_FOLDER%\*' -DestinationPath '..\sas-auto-analyzer-extension.zip' -Force"

REM Cleanup
rmdir /s /q "%TEMP_FOLDER%"

if exist "..\sas-auto-analyzer-extension.zip" (
    echo.
    echo ================================================
    echo SUCCESS! The extension has been packaged!
    echo ================================================
    echo.
    echo File created: sas-auto-analyzer-extension.zip
    echo Location: One folder up from here
    echo.
    echo You can now:
    echo 1. Upload this ZIP to your Vercel deployment
    echo 2. Share it with users to download
    echo 3. Users will extract it and load in Chrome
    echo.
    pause
) else (
    echo.
    echo ERROR: Failed to create ZIP file!
    echo Please check the files and try again.
    pause
    exit /b 1
)
