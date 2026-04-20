$ErrorActionPreference = "Stop"

if (-not $Global:AiShell) {
    Write-Error "AiShell configuration is not loaded."
    exit 1
}

$lastHistory = ""
try {
    $hist = Get-History -Count 1 -ErrorAction Stop
    if ($hist) {
        $lastHistory = $hist.CommandLine
    }
} catch {
    $lastHistory = ""
}

$lastExit = $global:LASTEXITCODE
$lastErr = ""
if ($Error.Count -gt 0 -and $null -ne $Error[0]) {
    $lastErr = $Error[0].ToString()
}

if ([string]::IsNullOrWhiteSpace($lastHistory) -and [string]::IsNullOrWhiteSpace($lastErr)) {
    Write-Error "No recent command/error context found."
    exit 1
}

$prompt = @"
Analyze the most recent PowerShell execution context.

Last command:
$lastHistory

LASTEXITCODE:
$lastExit

Most recent PowerShell error:
$lastErr

Explain what likely happened and suggest the most relevant next action.
"@

Invoke-AiBackend -Mode "ask" -Prompt $prompt

