@echo off
chcp 65001 >nul
title AinaHack 2026 - servidor
cd /d "%~dp0"

rem Busca Python (primer el llançador "py", després "python").
set PY=
where py >nul 2>nul && set PY=py -3
if not defined PY (
  where python >nul 2>nul && set PY=python
)
if not defined PY (
  echo.
  echo No trobo Python. Instal·la'l des de https://www.python.org/downloads/
  echo i marca l'opcio "Add python.exe to PATH". Despres torna a obrir aquest fitxer.
  pause
  exit /b 1
)

if not exist .venv (
  echo Preparant l'entorn per primera vegada, pot trigar un minut...
  %PY% -m venv .venv || (echo No s'ha pogut crear l'entorn virtual. & pause & exit /b 1)
)
call .venv\Scripts\activate.bat
python -m pip install --disable-pip-version-check -q -r requirements.txt || (echo Error instal·lant les dependencies. & pause & exit /b 1)

echo.
echo  ==========================================================
echo   Servidor en marxa: obre al navegador l'adreca
echo   que surt a sota (normalment http://127.0.0.1:8000).
echo   Si hi ha un fitxer .env, se'n llegeixen els models i la clau.
echo   NO tanquis aquesta finestra.
echo  ==========================================================
echo.
python scripts\serve.py
pause
