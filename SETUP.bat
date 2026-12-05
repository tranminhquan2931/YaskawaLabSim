@echo off
chcp 65001 >nul
cd /d "%~dp0"
title YaskawaLabSim - cai dat lan dau
where python >nul 2>nul || ( echo [LOI] Chua co Python. Cai Python 3.12 tu python.org, nho tick "Add python.exe to PATH". & pause & exit /b 1 )
python -m venv .venv || ( echo [LOI] khong tao duoc moi truong ao & pause & exit /b 1 )
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt || ( echo [LOI] pip that bai - kiem tra mang & pause & exit /b 1 )
echo.
echo === Chay kiem thu phan loi ===
python tests\test_core.py
echo.
echo Xong. Tu gio bam dup RUN.bat
pause
