@echo off
rem Double-click this, or run it from a terminal: the whole nightly check of Nocturne in one go.
rem Extra switches are passed on, for example:  tools\nightly.cmd -Quick
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0nightly.ps1" %*
exit /b %ERRORLEVEL%
