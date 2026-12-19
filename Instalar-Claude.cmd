@echo off
setlocal
echo Skills Bundle - Claude Code no WSL2
echo Requer o bundle do Codex no Windows para o Playwright.
echo Leia o README.md e profiles\wsl\git-flow.md antes de instalar.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" -ClaudeOnly
set "code=%ERRORLEVEL%"
if not "%code%"=="0" echo Falha na instalacao. Confira a mensagem acima.
if "%code%"=="0" echo Abra uma nova conversa no Claude Code do VS Code.
pause
exit /b %code%
