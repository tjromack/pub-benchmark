@echo off
rem Daily jury run for the Gemini free tier (20 calls a day; PB-DEC 037). Registered as the Windows scheduled task
rem "pub-benchmark daily jury" (03:00 daily, run as soon as possible if missed). Labels the next items, logs to
rem data\logs\jury-daily.log, and commits nothing. run_jury.py holds a lock, so it never overlaps a manual run.
cd /d "%~dp0.."
if not exist data\logs mkdir data\logs
set PYTHONIOENCODING=utf-8
echo ==== %date% %time% >> data\logs\jury-daily.log
.venv\Scripts\python.exe -u tools\run_jury.py >> data\logs\jury-daily.log 2>&1
echo ==== exit %errorlevel% >> data\logs\jury-daily.log
