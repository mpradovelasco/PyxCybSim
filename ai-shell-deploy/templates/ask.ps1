param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$Query
)

$ErrorActionPreference = "Stop"

if (-not $Query -or $Query.Count -eq 0) {
    Write-Error "Usage: ask <question>"
    exit 1
}

if (-not $Global:AiShell) {
    Write-Error "AiShell configuration is not loaded."
    exit 1
}

if (-not (Get-Command Invoke-AiBackend -ErrorAction SilentlyContinue)) {
    Write-Error "No backend configured. Define Invoke-AiBackend in ai-shell\config\backend.ps1"
    exit 1
}

$q = ($Query -join " ").Trim()
$ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
$logDir = $Global:AiShell.LogDir
$logFile = Join-Path $logDir ("ask-" + (Get-Date -Format "yyyyMMdd") + ".log")

if (-not (Test-Path -LiteralPath $logDir)) {
    New-Item -ItemType Directory -Force -Path $logDir | Out-Null
}

"[$ts] $q" | Add-Content -Path $logFile

Invoke-AiBackend -Mode "ask" -Prompt $q
