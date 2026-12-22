@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Creo ambiente Python...
  python -m venv .venv
  .venv\Scripts\python.exe -m pip install fastapi "uvicorn[standard]" httpx psutil nvidia-ml-py
)
start "" http://127.0.0.1:8766
.venv\Scripts\python.exe swarm\server.py
