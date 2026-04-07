$scriptDir   = Split-Path -Parent $PSCommandPath
$aiShellHome = Split-Path -Parent $scriptDir
$repoRoot    = Split-Path -Parent $aiShellHome

$Global:AiShell = @{
    Home        = $aiShellHome
    RepoRoot    = $repoRoot
    LogDir      = Join-Path $aiShellHome "logs"
    Backend     = "aider"
    ReadOnly    = $true
}

