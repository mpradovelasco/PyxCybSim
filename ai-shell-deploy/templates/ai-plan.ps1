param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$Prompt,

    [string[]]$Files,
    [string[]]$ReadFiles,
    [string]$Profile = "plan"
)

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
. (Join-Path $scriptDir "..\config\backend.ps1")

if ($Files -and $Files.Count -gt 0) {
    if ($ReadFiles -and $ReadFiles.Count -gt 0) {
        Invoke-AiBackend -Mode "ask" -Prompt $Prompt -Files $Files -ReadFiles $ReadFiles -Profile $Profile
    }
    else {
        Invoke-AiBackend -Mode "ask" -Prompt $Prompt -Files $Files -Profile $Profile
    }
}
else {
    if ($ReadFiles -and $ReadFiles.Count -gt 0) {
        Invoke-AiBackend -Mode "ask" -Prompt $Prompt -ReadFiles $ReadFiles -Profile $Profile
    }
    else {
        Invoke-AiBackend -Mode "ask" -Prompt $Prompt -Profile $Profile
    }
}