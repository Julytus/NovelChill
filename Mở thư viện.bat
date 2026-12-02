@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Thu vien truyen
python _tools\serve.py --lan
if errorlevel 1 pause
