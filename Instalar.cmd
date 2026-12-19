@echo off
setlocal
echo Skills Bundle - Codex no Windows e WSL2
echo Perfil pessoal completo, incluindo Git Flow e push apos finish.
echo Leia o README.md e profiles\wsl\git-flow.md antes de instalar.
echo Para escolher outra distro, use install.ps1 -Distro NOME.
echo.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
set "code=%ERRORLEVEL%"
if not "%code%"=="0" echo Falha na instalacao. Veja o erro acima e a secao de ajuda no README.
if "%code%"=="0" echo Abra uma conversa nova no Codex do VS Code e do Windows.
pause
exit /b %code%
