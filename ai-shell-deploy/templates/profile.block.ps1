# >>> ai-shell start >>>
$AiShellRoot = "__AI_SHELL_ROOT__"
$AiShellCfg  = Join-Path $AiShellRoot "config"
$AiShellBin  = Join-Path $AiShellRoot "bin"

foreach ($cfg in @("ai-shell.ps1", "backend.ps1", "user.local.ps1")) {
    $cfgPath = Join-Path $AiShellCfg $cfg
    if (Test-Path -LiteralPath $cfgPath) {
        try {
            . $cfgPath
        }
        catch {
            Write-Warning ("Failed to load config script {0}: {1}" -f $cfg, $_.Exception.Message)
        }
    }
}

function Invoke-AiShellSimpleScript {
    param(
        [Parameter(Mandatory = $true)][string]$ScriptName,
        [Parameter(ValueFromRemainingArguments = $true)][object[]]$Arguments
    )

    $scriptPath = Join-Path $AiShellBin $ScriptName
    if (-not (Test-Path -LiteralPath $scriptPath)) {
        Write-Warning ("ai-shell script not found: {0}" -f $scriptPath)
        return
    }

    try {
        & $scriptPath @Arguments
    }
    catch {
        Write-Warning ("Failed to run {0}: {1}" -f $ScriptName, $_.Exception.Message)
    }
}

function ask       { Invoke-AiShellSimpleScript "ask.ps1"       @args }
function explain   { Invoke-AiShellSimpleScript "explain.ps1"   @args }
function ai-status { Invoke-AiShellSimpleScript "ai-status.ps1" @args }
function ask-file  { Invoke-AiShellSimpleScript "ask-file.ps1"  @args }
function ask-last  { Invoke-AiShellSimpleScript "ask-last.ps1"  @args }
function ask-cmd   { Invoke-AiShellSimpleScript "ask-cmd.ps1"   @args }

function ai-plan {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory = $true, Position = 0)]
        [string]$Prompt,

        [string[]]$Files,
        [string[]]$ReadFiles,
        [string]$Profile = "plan"
    )

    $scriptPath = Join-Path $AiShellBin "ai-plan.ps1"
    if (-not (Test-Path -LiteralPath $scriptPath)) {
        Write-Warning ("ai-shell script not found: {0}" -f $scriptPath)
        return
    }

    try {
        if ($Files -and $Files.Count -gt 0) {
            if ($ReadFiles -and $ReadFiles.Count -gt 0) {
                & $scriptPath -Prompt $Prompt -Files $Files -ReadFiles $ReadFiles -Profile $Profile
            }
            else {
                & $scriptPath -Prompt $Prompt -Files $Files -Profile $Profile
            }
        }
        else {
            if ($ReadFiles -and $ReadFiles.Count -gt 0) {
                & $scriptPath -Prompt $Prompt -ReadFiles $ReadFiles -Profile $Profile
            }
            else {
                & $scriptPath -Prompt $Prompt -Profile $Profile
            }
        }
    }
    catch {
        Write-Warning ("Failed to run ai-plan.ps1: {0}" -f $_.Exception.Message)
    }
}

function ai-arch {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory = $true, Position = 0)]
        [string]$Prompt,

        [string[]]$Files,
        [string[]]$ReadFiles,
        [string]$Profile = "architect",
        [switch]$AutoAcceptArchitect
    )

    $scriptPath = Join-Path $AiShellBin "ai-arch.ps1"
    if (-not (Test-Path -LiteralPath $scriptPath)) {
        Write-Warning ("ai-shell script not found: {0}" -f $scriptPath)
        return
    }

    try {
        if ($Files -and $Files.Count -gt 0) {
            if ($ReadFiles -and $ReadFiles.Count -gt 0) {
                if ($AutoAcceptArchitect.IsPresent) {
                    & $scriptPath -Prompt $Prompt -Files $Files -ReadFiles $ReadFiles -Profile $Profile -AutoAcceptArchitect
                }
                else {
                    & $scriptPath -Prompt $Prompt -Files $Files -ReadFiles $ReadFiles -Profile $Profile
                }
            }
            else {
                if ($AutoAcceptArchitect.IsPresent) {
                    & $scriptPath -Prompt $Prompt -Files $Files -Profile $Profile -AutoAcceptArchitect
                }
                else {
                    & $scriptPath -Prompt $Prompt -Files $Files -Profile $Profile
                }
            }
        }
        else {
            if ($ReadFiles -and $ReadFiles.Count -gt 0) {
                if ($AutoAcceptArchitect.IsPresent) {
                    & $scriptPath -Prompt $Prompt -ReadFiles $ReadFiles -Profile $Profile -AutoAcceptArchitect
                }
                else {
                    & $scriptPath -Prompt $Prompt -ReadFiles $ReadFiles -Profile $Profile
                }
            }
            else {
                if ($AutoAcceptArchitect.IsPresent) {
                    & $scriptPath -Prompt $Prompt -Profile $Profile -AutoAcceptArchitect
                }
                else {
                    & $scriptPath -Prompt $Prompt -Profile $Profile
                }
            }
        }
    }
    catch {
        Write-Warning ("Failed to run ai-arch.ps1: {0}" -f $_.Exception.Message)
    }
}
# <<< ai-shell end <<<
