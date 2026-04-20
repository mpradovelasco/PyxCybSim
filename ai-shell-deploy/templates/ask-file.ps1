param(
    [Parameter(Mandatory = $true)]
    [string]$Path,

    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$Question
)

$ErrorActionPreference = "Stop"

if (-not $Global:AiShell) {
    Write-Error "AiShell configuration is not loaded."
    exit 1
}

$resolved = Resolve-Path -LiteralPath $Path -ErrorAction Stop
$filePath = $resolved.Path

if (-not (Test-Path -LiteralPath $filePath -PathType Leaf)) {
    Write-Error "File not found: $Path"
    exit 1
}

$info = Get-Item -LiteralPath $filePath
$maxBytes = 200KB
if ($info.Length -gt $maxBytes) {
    Write-Error "File too large for ask-file (> 200 KB). Pass a smaller file or a relevant excerpt."
    exit 1
}

$content = Get-Content -LiteralPath $filePath -Raw
$q = if ($Question -and $Question.Count -gt 0) { ($Question -join " ").Trim() } else { "Explain this file: purpose, structure, and possible improvements." }

$prompt = @"
Analyze the following file from the project.

File path:
$filePath

Question:
$q

File content:
$content
"@

Invoke-AiBackend -Mode "ask" -Prompt $prompt

