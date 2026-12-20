@echo off
rem The profiling run: frame rate for every room view under every graphics preset, through the open
rem Nocturne editor. About 4 minutes. Report: reports\perf\latest.md. Switches are passed on, e.g. -Force
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0build\perf_profile.ps1" %*
exit /b %ERRORLEVEL%
