@echo off
cd /d "%~dp0"
python Nexus.py --demo
if errorlevel 1 pause
