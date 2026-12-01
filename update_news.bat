@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" manage.py update_news >> update_news.log 2>&1
