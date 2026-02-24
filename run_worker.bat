@echo off
REM Author: Matheus C. Pestana
REM Executa o worker de ingestão usando o venv do projeto.

cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Erro: .venv nao encontrado. Crie com: uv venv
  exit /b 1
)
.venv\Scripts\python.exe -m worker
exit /b %ERRORLEVEL%
