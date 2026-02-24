@echo off
REM Author: Matheus C. Pestana
REM Executa worker e app: abre o worker em uma janela e o app nesta janela.
REM Feche esta janela para encerrar o app; feche a janela "Yabloko Worker" para encerrar o worker.

cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Erro: .venv nao encontrado. Crie com: uv venv
  exit /b 1
)

echo Iniciando worker em nova janela...
start "Yabloko Worker" cmd /c "%~dp0run_worker.bat"
timeout /t 2 /nobreak >nul
echo Iniciando app...
echo.
call "%~dp0run_app.bat"
exit /b %ERRORLEVEL%
