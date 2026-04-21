@echo off
title Zoho AI Backend
echo ============================================
echo  Zoho Projects AI Chatbot - Backend
echo ============================================
echo.

REM Check .env exists
if not exist "backend\.env" (
    echo ERROR: backend\.env not found.
    echo Copy backend\.env.example to backend\.env and fill in your credentials.
    pause
    exit /b 1
)

REM Run from project root so 'backend' package resolves correctly
backend\.venv\Scripts\python backend\start.py
pause
