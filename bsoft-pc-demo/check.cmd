@echo off
setlocal
set "PYTHON=%~dp0vendor\python\windows-x64\python.exe"
if not exist "%PYTHON%" (
  echo Missing bundled Python at "%PYTHON%". Restore the complete Windows x64 skill directory. 1>&2
  exit /b 1
)
"%PYTHON%" -B "%~dp0scripts\check_environment.py" %*
exit /b %errorlevel%
