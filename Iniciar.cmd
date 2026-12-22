@echo off
cd /d "%~dp0"
python Nexus.py
if errorlevel 1 pause
