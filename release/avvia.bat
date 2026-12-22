@echo off
rem Avvio dello swarm cerebrale su Windows: doppio clic. Le opzioni sono quelle di avvia.py.
cd /d "%~dp0"
where py >nul 2>nul && py -3 -c "" >nul 2>nul && (
  py -3 avvia.py %*
  goto fine
)
python -c "" >nul 2>nul && (
  python avvia.py %*
  goto fine
)
echo Python non trovato. Installalo da https://www.python.org/downloads/ (3.10 o piu' recente) e riprova.
cmd /c exit 1
:fine
set esito=%errorlevel%
if not "%esito%"=="0" pause
exit /b %esito%
