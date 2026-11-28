@echo off
rem BullTrace Stand in Chrome oder Edge als eigenes Fenster oeffnen.
rem Die Seite braucht kein Internet. Firefox kann nicht mit dem Geraet sprechen.
set "SEITE=%~dp0index.html"
set "ADRESSE=file:///%SEITE:\=/%"

if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" (
  start "" "%ProgramFiles%\Google\Chrome\Application\chrome.exe" --app="%ADRESSE%"
  exit /b
)
if exist "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" (
  start "" "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" --app="%ADRESSE%"
  exit /b
)
if exist "%LocalAppData%\Google\Chrome\Application\chrome.exe" (
  start "" "%LocalAppData%\Google\Chrome\Application\chrome.exe" --app="%ADRESSE%"
  exit /b
)
start "" msedge --app="%ADRESSE%"
