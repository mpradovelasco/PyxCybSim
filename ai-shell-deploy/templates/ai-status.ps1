$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "AI Shell status" -ForegroundColor Cyan
Write-Host "--------------" -ForegroundColor Cyan

if (-not $Global:AiShell) {
    Write-Host "AiShell: not loaded" -ForegroundColor Red
    exit 1
}

$userDocs = [Environment]::GetFolderPath("MyDocuments")
$ps7AllHosts = Join-Path $userDocs "PowerShell\Profile.ps1"
$ps7Current  = Join-Path $userDocs "PowerShell\Microsoft.PowerShell_profile.ps1"
$wpsAllHosts = Join-Path $userDocs "WindowsPowerShell\Profile.ps1"
$wpsCurrent  = Join-Path $userDocs "WindowsPowerShell\Microsoft.PowerShell_profile.ps1"

Write-Host ("Shell version         : {0}" -f $PSVersionTable.PSVersion)
Write-Host ("Shell edition         : {0}" -f $PSVersionTable.PSEdition)
Write-Host ("Current host          : {0}" -f $Host.Name)
Write-Host ("Current profile       : {0}" -f $PROFILE.CurrentUserCurrentHost)
Write-Host ("Current all-hosts     : {0}" -f $PROFILE.CurrentUserAllHosts)
Write-Host ""
Write-Host ("Backend               : {0}" -f $Global:AiShell.Backend)
Write-Host ("RepoRoot              : {0}" -f $Global:AiShell.RepoRoot)
Write-Host ("LogDir                : {0}" -f $Global:AiShell.LogDir)
Write-Host ("PromptRoot            : {0}" -f $Global:AiShell.PromptRoot)
Write-Host ("AiderConfig           : {0}" -f $Global:AiShell.AiderConfig)
Write-Host ("DefaultAskProfile     : {0}" -f $Global:AiShell.DefaultAskProfile)
Write-Host ("DefaultPlanProfile    : {0}" -f $Global:AiShell.DefaultPlanProfile)
Write-Host ("DefaultEditProfile    : {0}" -f $Global:AiShell.DefaultEditProfile)
Write-Host ("DefaultArchitectProfile: {0}" -f $Global:AiShell.DefaultArchitectProfile)
Write-Host ("AutoAcceptArchitect   : {0}" -f $Global:AiShell.AutoAcceptArchitect)
Write-Host ""
Write-Host "Profile targets"
Write-Host "---------------"
Write-Host ("PS7 all-hosts         : {0}" -f $ps7AllHosts)
Write-Host ("PS7 current-host      : {0}" -f $ps7Current)
Write-Host ("WindowsPS all-hosts   : {0}" -f $wpsAllHosts)
Write-Host ("WindowsPS current-host: {0}" -f $wpsCurrent)

$hasAider = $null -ne (Get-Command aider -ErrorAction SilentlyContinue)
Write-Host ""
Write-Host ("Aider                 : {0}" -f ($(if ($hasAider) { "available" } else { "not found" })))

$model = if ([string]::IsNullOrWhiteSpace($env:AIDER_MODEL)) { "<not set>" } else { $env:AIDER_MODEL }
$editorModel = if ([string]::IsNullOrWhiteSpace($env:AIDER_EDITOR_MODEL)) { "<not set>" } else { $env:AIDER_EDITOR_MODEL }
Write-Host ("AIDER_MODEL           : {0}" -f $model)
Write-Host ("AIDER_EDITOR_MODEL    : {0}" -f $editorModel)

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
