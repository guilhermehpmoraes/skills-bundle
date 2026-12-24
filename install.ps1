#Requires -Version 5.1
[CmdletBinding()]
param(
    [string] $Distro = '',
    [switch] $Check,
    [switch] $Simulate,
    [switch] $Claude,
    [switch] $ClaudeOnly,
    [switch] $ClaudeWindows
)
$ErrorActionPreference = 'Stop'
if ($Check -and $Simulate) { throw 'Choose -Check or -Simulate.' }
if ($Claude -and $ClaudeOnly) { throw 'Choose -Claude or -ClaudeOnly.' }
$mode = if ($Check) { 'check' } elseif ($Simulate) { 'simulate' } else { 'install' }
$runtime = Join-Path $HOME '.cache\codex-runtimes\codex-primary-runtime\dependencies'
$python = Join-Path $runtime 'python\python.exe'
$node = Join-Path $runtime 'node\bin\node.exe'
if (!(Test-Path -LiteralPath $python) -or !(Test-Path -LiteralPath $node)) {
    throw 'Abra o Codex App no Windows e conclua a configuracao do runtime antes de instalar.'
}
if (!(Test-Path -LiteralPath (Join-Path $PSScriptRoot 'install.py'))) {
    throw 'Extraia o repositorio inteiro antes de instalar.'
}
$wslArgs = @()
if ($Distro) { $wslArgs = @('--distribution', $Distro) }
$previousExe = $env:BUNDLE_CODEX_EXE
try {
    if (Get-Command Get-AppxPackage -ErrorAction SilentlyContinue) {
        $app = Get-AppxPackage -Name OpenAI.Codex -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($app) { $env:BUNDLE_CODEX_EXE = Join-Path $app.InstallLocation 'app\resources\codex.exe' }
    }
    if ($mode -eq 'install') {
        if (!$ClaudeOnly) { Write-Host 'Codex no Windows e no WSL2.' }
        if ($Claude -or $ClaudeOnly) { Write-Host 'Claude Code no WSL2.' }
        if ($ClaudeWindows) { Write-Host 'Claude Code no Windows (Superpowers e orquestracao).' }
        Write-Host 'O perfil WSL2 inclui as regras pessoais de Git Flow e push apos finish.'
        Write-Host 'Revise profiles/wsl/git-flow.md e o README antes de executar.'
    }
    if (!$ClaudeOnly) {
        foreach ($action in @('preflight', $mode)) {
            & $python -B -X utf8 -u (Join-Path $PSScriptRoot 'install.py') $action
            if ($LASTEXITCODE -ne 0) { throw "Falha no Windows ($action)." }
            & wsl.exe @wslArgs --cd $PSScriptRoot --exec python3 -B -X utf8 -u install.py $action --windows-home $HOME
            if ($LASTEXITCODE -ne 0) {
                throw "Falha no WSL ($action). Confira a distro, Python 3.11+, curl e a extensao remota do Codex."
            }
        }
        Write-Host "OK - Windows + WSL2 ($mode)."
    }
    if ($Claude -or $ClaudeOnly) {
        & wsl.exe @wslArgs --cd $PSScriptRoot --exec python3 -B -X utf8 -u install_claude.py $mode --windows-home $HOME
        if ($LASTEXITCODE -ne 0) { throw "Falha no Claude Code ($mode)." }
        Write-Host "OK - Claude Code no WSL2 ($mode)."
    }
    if ($ClaudeWindows) {
        & $python -B -X utf8 -u (Join-Path $PSScriptRoot 'install_claude.py') $mode --native-windows
        if ($LASTEXITCODE -ne 0) { throw "Falha no Claude Code no Windows ($mode)." }
        Write-Host "OK - Claude Code no Windows ($mode)."
    }
} finally {
    $env:BUNDLE_CODEX_EXE = $previousExe
}
