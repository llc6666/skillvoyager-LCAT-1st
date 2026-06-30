@echo off
cd /d "%~dp0"
start "SkillVoyager" python skillvoyager.py
timeout /t 2 /nobreak > nul
start http://127.0.0.1:8765
