param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$Request
)

$ErrorActionPreference = "Stop"

if (-not $Global:AiShell) {
    Write-Error "AiShell configuration is not loaded."
    exit 1
}

if (-not $Request -or $Request.Count -eq 0) {
    Write-Error "Usage: ask-cmd <request>"
    exit 1
}

$r = ($Request -join " ").Trim()

$prompt = @"
Generate a PowerShell command or short command sequence for the following request.
Rules:
- Prefer PowerShell-native commands.
- Be concise.
- Explain briefly what the command does.
- Do not assume external tools unless clearly needed.

Request:
$r
"@

Invoke-AiBackend -Mode "ask" -Prompt $prompt

