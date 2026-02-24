@echo off
REM Author: Matheus C. Pestana
REM Executa o app Streamlit (cliente) usando o venv do projeto.

cd /d "%~dp0"
if not exist ".venv\Scripts\streamlit.exe" (
  echo Erro: .venv nao encontrado ou streamlit nao instalado. Instale com: uv pip install -r requirements.txt
  exit /b 1
)
.venv\Scripts\streamlit.exe run app/streamlit_app.py %*
exit /b %ERRORLEVEL%
