@echo off
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0apps\windows\motedeck\build\run-dev.ps1"
