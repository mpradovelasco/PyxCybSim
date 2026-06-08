$scriptDir   = Split-Path -Parent $PSCommandPath
$aiShellHome = Split-Path -Parent $scriptDir
$repoRoot    = Split-Path -Parent $aiShellHome

$Global:AiShell = @{
    Home                    = $aiShellHome
    RepoRoot                = $repoRoot
    LogDir                  = Join-Path $aiShellHome "logs"
    PromptRoot              = Join-Path $aiShellHome "prompts"
    Backend                 = "aider"
    ReadOnly                = $true
    AiderConfig             = Join-Path $repoRoot ".aider.conf.yml"
    DefaultAskProfile       = "ask"
    DefaultPlanProfile      = "plan"
    DefaultEditProfile      = "refactor"
    DefaultArchitectProfile = "architect"
    AutoAcceptArchitect     = $false
}
