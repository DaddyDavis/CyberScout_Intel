@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
title CyberScout Intel - DeVry Coursework Distiller
cd /d "%~dp0"
cls

echo ======================================================================
echo              CYBERSCOUT INTEL: DEVRY COURSEWORK DISTILLER
echo                 Powered by NVIDIA RTX 3050 and Ollama
echo ======================================================================
echo.

C:\Users\daddy\miniconda3\python.exe intel_distiller.py

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] CyberScout Intel exited with code: %ERRORLEVEL%
    pause
)
