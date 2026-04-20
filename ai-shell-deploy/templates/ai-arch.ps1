param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$Prompt,

    [string[]]$Files,
    [string[]]$ReadFiles,
    [string]$Profile = "architect",
    [switch]$AutoAcceptArchitect
)

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
. (Join-Path $scriptDir "..\config\backend.ps1")

if ($Files -and $Files.Count -gt 0) {
    if ($ReadFiles -and $ReadFiles.Count -gt 0) {
        if ($AutoAcceptArchitect.IsPresent) {
            Invoke-AiBackend -Mode "architect" -Prompt $Prompt -Files $Files -ReadFiles $ReadFiles -Profile $Profile -AutoAcceptArchitect
        }
        else {
            Invoke-AiBackend -Mode "architect" -Prompt $Prompt -Files $Files -ReadFiles $ReadFiles -Profile $Profile
        }
    }
    else {
        if ($AutoAcceptArchitect.IsPresent) {
            Invoke-AiBackend -Mode "architect" -Prompt $Prompt -Files $Files -Profile $Profile -AutoAcceptArchitect
        }
        else {
            Invoke-AiBackend -Mode "architect" -Prompt $Prompt -Files $Files -Profile $Profile
        }
    }
}
else {
    if ($ReadFiles -and $ReadFiles.Count -gt 0) {
        if ($AutoAcceptArchitect.IsPresent) {
            Invoke-AiBackend -Mode "architect" -Prompt $Prompt -ReadFiles $ReadFiles -Profile $Profile -AutoAcceptArchitect
        }
        else {
            Invoke-AiBackend -Mode "architect" -Prompt $Prompt -ReadFiles $ReadFiles -Profile $Profile
        }
    }
    else {
        if ($AutoAcceptArchitect.IsPresent) {
            Invoke-AiBackend -Mode "architect" -Prompt $Prompt -Profile $Profile -AutoAcceptArchitect
        }
        else {
            Invoke-AiBackend -Mode "architect" -Prompt $Prompt -Profile $Profile
        }
    }
}