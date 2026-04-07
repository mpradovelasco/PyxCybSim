$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "AI Shell status" -ForegroundColor Cyan
Write-Host "--------------" -ForegroundColor Cyan

if (-not $Global:AiShell) {
    Write-Host "AiShell: not loaded" -ForegroundColor Red
    exit 1
}

Write-Host ("Backend   : {0}" -f $Global:AiShell.Backend)
Write-Host ("RepoRoot  : {0}" -f $Global:AiShell.RepoRoot)
Write-Host ("LogDir    : {0}" -f $Global:AiShell.LogDir)

$hasAider = $null -ne (Get-Command aider -ErrorAction SilentlyContinue)
Write-Host ("Aider     : {0}" -f ($(if ($hasAider) { "available" } else { "not found" })))

$model = if ([string]::IsNullOrWhiteSpace($env:AIDER_MODEL)) { "<not set>" } else { $env:AIDER_MODEL }
Write-Host ("AIDER_MODEL: {0}" -f $model)

$providers = @(
    "OPENAI_API_KEY",
    "OPENROUTER_API_KEY",
    "ANTHROPIC_API_KEY",
    "GEMINI_API_KEY"
)

foreach ($name in $providers) {
    $val = [Environment]::GetEnvironmentVariable($name, "Process")
    if ([string]::IsNullOrWhiteSpace($val)) {
        $val = [Environment]::GetEnvironmentVariable($name, "User")
    }
    $state = if ([string]::IsNullOrWhiteSpace($val)) { "not set" } else { "set" }
    Write-Host ("{0}: {1}" -f $name, $state)
}

Write-Host ""
